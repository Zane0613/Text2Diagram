from typing import List, Dict, Any, Optional
from pydantic import BaseModel

# ==========================================
# Discourse Analyzer Models
# ==========================================

class DiscourseSentence(BaseModel):
    sid: str
    text: str
    intents: List[str]
    cue_tokens: List[str]
    entities: List[Dict[str, Any]]

class DiscourseChunk(BaseModel):
    sentences: List[DiscourseSentence]

# ==========================================
# Concept Canonicalizer Models
# ==========================================

class ConceptNode(BaseModel):
    node_id: str
    label: str
    aliases: List[str]
    type: str
    mentions: List[str]
    definition_source: List[str]
    significance: int
    significance_explain: str

class ConceptNodes(BaseModel):
    """Canonical concept nodes extracted from discourse."""
    doc_id: str
    nodes: List[ConceptNode]

# ==========================================
# Relation Inducer Models
# ==========================================

class RelationEdge(BaseModel):
    edge_id: str
    source: str
    target: str
    relation: str
    modality: str
    polarity: str
    intent_source: str
    cue_tokens: List[str]
    significance: int
    significance_explain: str

class ConceptEdges(BaseModel):
    """Semantic relations between canonical concept nodes."""
    doc_id: str
    edges: List[RelationEdge]

# ==========================================
# View Synthesizer Models
# ==========================================

class ViewNode(BaseModel):
    node_id: str
    label: str
    type: str
    significance: int

class ViewEdge(BaseModel):
    edge_id: str
    source: str
    target: str
    relation: str
    modality: str
    polarity: str
    significance: int
    view_tags: List[str]

class LayerPolicy(BaseModel):
    keep_all_significance_3: bool
    max_significance_2: int
    max_significance_1: int
    edge_priority: List[str]

class ConceptMap(BaseModel):
    """Layered concept map with synthesized views."""
    doc_id: str
    views: List[str]
    nodes: List[ViewNode]
    edges: List[ViewEdge]
    layer_policy: LayerPolicy

# ==========================================
# Hierarchy Builder Models
# ==========================================

class GroupMember(BaseModel):
    ref: str
    kind: str

class GroupRelation(BaseModel):
    source: str
    target: str
    relation: str
    modality: Optional[str] = None
    polarity: Optional[str] = None
    significance: Optional[int] = None
    derived_from: Optional[List[str]] = None

class Group(BaseModel):
    id: str
    label: str
    level: int
    members: List[GroupMember]
    relations: List[GroupRelation]
    group_relation: str

class ConceptHierarchy(BaseModel):
    """Hierarchical grouping of concepts."""
    root_group: str
    groups: List[Group]
    doc_id: Optional[str] = None

# ==========================================
# Knowledge Architect Models
# ==========================================

class KANode(BaseModel):
    node_id: str
    label: str
    aliases: Optional[List[str]] = []
    type: str
    significance: int
    significance_explain: Optional[str] = None

class KAEdge(BaseModel):
    edge_id: str
    source: str
    target: str
    relation: str
    view_tags: List[str]
    modality: str
    polarity: str
    significance: int

class KAGroupMember(BaseModel):
    ref: str
    kind: str

class KAGroup(BaseModel):
    id: str
    label: str
    level: int
    group_relation: str
    members: List[KAGroupMember]

class KAHierarchy(BaseModel):
    root_group: str
    groups: List[KAGroup]

class KnowledgeGraph(BaseModel):
    doc_id: str
    nodes: List[KANode]
    edges: List[KAEdge]
    hierarchy: KAHierarchy
