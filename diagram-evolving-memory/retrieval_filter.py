from dataclasses import dataclass, field
from typing import Dict, List, Literal, Optional, Any


Op = Literal["AND", "OR"]
BoolNode = Dict[str, Any]


def normalize_token(s: str) -> str:
    # Returns a normalized token without spaces, using underscores
    parts = (
        s.strip()
        .lower()
        .replace("-", " ")
        .replace("/", " ")
        .replace("&", " and ")
        .replace(".", " ")
        .replace(",", " ")
        .split()
    )
    return "_".join(parts)


def normalized_key(*parts: str) -> str:
    return "_".join(filter(None, (normalize_token(p) for p in parts)))


@dataclass(frozen=True)
class RetrievalFilterGroup:
    field_prefix: str  # e.g., social_skill, casel_competency, scenario_contextual_type
    operation: Op = "AND"
    options: List[str] = field(default_factory=list)

    def is_empty(self) -> bool:
        return not self.options

    def to_bool_node(self) -> Optional[BoolNode]:
        if self.is_empty():
            return None
        leaves = [{f"{normalized_key(self.field_prefix, opt)}": True} for opt in self.options]
        if len(leaves) == 1:
            return leaves[0]
        return {"$and": leaves} if self.operation == "AND" else {"$or": leaves}

    def to_flag_dict_and(self) -> Dict[str, Any]:
        if self.is_empty():
            return {}
        return {f"{normalized_key(self.field_prefix, opt)}": True for opt in self.options}


@dataclass(frozen=True)
class RetrievalFilter:
    combine: Op = "AND"
    groups: Dict[str, RetrievalFilterGroup] = field(default_factory=dict)


    FIELD_PREFIX_REGISTRY: Dict[str, str] = field(
        default_factory=lambda: {
            "guideline": "guideline_domain",
            "principle": "principle_domain",
            "samples": "samples_domain",
            "strategy": "strategy_domain",
        },
        init=False,
        repr=False,
        compare=False,
    )

    def is_empty(self) -> bool:
        return not any(not g.is_empty() for g in self.groups.values())

    def compile_to_bool_tree(self) -> Optional[BoolNode]:
        nodes = []
        for group in self.groups.values():
            node = group.to_bool_node()
            if node:
                nodes.append(node)
        if not nodes:
            return None
        if len(nodes) == 1:
            return nodes[0]
        return {"$and": nodes} if self.combine == "AND" else {"$or": nodes}

    def compile_to_flag_dict(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        for group in self.groups.values():
            out.update(group.to_flag_dict_and())
        return out

    @classmethod
    def from_dict(cls, spec: Dict[str, Any]) -> "RetrievalFilter":
        """Constructs a RetrievalFilter from a specification dictionary."""
        combine: Op = spec.get("combine", "AND").upper()
        if combine not in ("AND", "OR"):
            raise ValueError("combine must be 'AND' or 'OR'")
        tmp = cls(combine=combine, groups={})
        registry = tmp.FIELD_PREFIX_REGISTRY

        groups: Dict[str, RetrievalFilterGroup] = {}
        for name, cfg in spec.items():
            if name == "combine":
                continue
            if not isinstance(cfg, dict):
                raise ValueError(f"Group '{name}' must be a dict with 'options' and optional 'operation'")
            operation: Op = cfg.get("operation", "AND").upper()
            if operation not in ("AND", "OR"):
                raise ValueError(f"operation for group '{name}' must be 'AND' or 'OR'")
            options: List[str] = cfg.get("options", []) or []
            field_prefix = registry.get(name, name)
            groups[name] = RetrievalFilterGroup(field_prefix=field_prefix, operation=operation, options=options)

        return cls(combine=combine, groups=groups)

    def to_langchain_format(self) -> Dict[str, Any]:
        """
        Produce a LangChain-compatible boolean filter structure using flag-style metadata keys:
          - social_skill_<opt>: True
          - casel_competency_<opt>: True
          - scenario_contextual_type_<opt>: True
        Uses $and/$or across groups according to self.combine, and within groups according to each group.operation.
        Returns {} if empty (meaning no filter).
        """
        tree = self.compile_to_bool_tree()
        return tree or {}

    def to_chroma_format(self) -> Dict[str, Any]:
        """
        Produce a Chroma-style filter dict.
        Conventions:
          - For OR groups: {"<plural_key>": {"$in": [<Label1>, <Label2>, ...]}}
          - For AND groups: we express as an $and of flag checks to retain semantics, e.g.:
                {"$and": [{"social_skill_communication": True}, {"social_skill_decision_making": True}]}
            because Chroma's simple {"field": {"$in": [...]}} cannot represent AND of multiple values on same field.

        Plural keys used for $in (common in your code/comments):
          - skill -> "social_skills"
          - competency -> "casel_competencies"
          - category -> "scenario_types" (or "scenario_contextual_types" if you prefer)
          - interaction -> "scenario_interaction_goal_types"
          - difficulty -> "difficulty_levels"

        Note: If your existing pipeline expects a different pluralization or field, adjust the mapping below.
        """
        if self.is_empty():
            return {}

        # Map group name -> plural field for $in, and also keep prefix for flag fallback
        plural_field_map = {
            "guideline": "guideline",
            "principle": "principle",
            "samples": "samples",
            "strategy": "strategy",
        }

        and_accum: List[Dict[str, Any]] = []
        or_accum_groups: List[Dict[str, Any]] = []

        for name, group in self.groups.items():
            if group.is_empty():
                continue

            plural_field = plural_field_map.get(name)
            # Human-readable labels as values for $in (not normalized),
            # because upstream _convert_filters_to_langchain expects those labels and normalizes them.
            values = list(group.options)

            if group.operation == "OR" and plural_field:
                # Prefer $in for OR groups
                or_clause = {plural_field: {"$in": values}}
                or_accum_groups.append(or_clause)
            else:
                # Fallback to flag leaves to preserve AND (or when we don't have a plural field)
                leaves = [{f"{normalized_key(group.field_prefix, opt)}": True} for opt in group.options]
                if not leaves:
                    continue
                if group.operation == "AND":
                    and_accum.extend(leaves)
                else: # group.operation == "OR"
                    if len(leaves) == 1:
                        # It's a single OR condition, just add it to the main list
                        or_accum_groups.append(leaves[0])
                    else:
                        # group.operation == "OR" but no plural mapping: use {"$or": leaves}
                        or_accum_groups.append({"$or": leaves})

        # Combine across groups using self.combine
        # Cases:
        # - Only AND leaves -> AND
        # - Only OR groups -> OR
        # - Mixed -> wrap according to self.combine
        clauses: List[Dict[str, Any]] = []

        if and_accum:
            if len(and_accum) == 1:
                clauses.append(and_accum[0])
            else:
                clauses.append({"$and": and_accum})

        clauses.extend(or_accum_groups)

        if not clauses:
            return {}

        if len(clauses) == 1:
            return clauses[0]

        return {"$and": clauses} if self.combine == "AND" else {"$or": clauses}


# --------- Example usage ---------

if __name__ == "__main__":
    test_filters = {
        "combine": "AND",
        "competency": {"options": ["self-management", "social awareness"], "operation": "AND"},
        "skill": {"options": ["communication", "decision-making", "growth mindset", "perspective-taking"], "operation": "OR"},
        "category": {"options": ["workplace", "personal"], "operation": "OR"},
    }

    rf = RetrievalFilter.from_dict(test_filters)

    print("LangChain format:")
    print(rf.to_langchain_format())

    print("\nChroma format:")
    print(rf.to_chroma_format())