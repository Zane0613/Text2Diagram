const fs = require('fs');

function readStdin() {
  return new Promise((resolve, reject) => {
    let data = '';
    process.stdin.setEncoding('utf8');
    process.stdin.on('data', chunk => data += chunk);
    process.stdin.on('end', () => resolve(data));
    process.stdin.on('error', err => reject(err));
  });
}

async function main() {
  try {
    const inputStr = await readStdin();
    const input = inputStr ? JSON.parse(inputStr) : {};
  const layout = (input.layout || 'dagre').toLowerCase();
  // allow specifying dagre rank direction via top-level keys:
  // - input.rankdir (e.g. 'LR' or 'TB')
  // - input.direction
  // - input.options && input.options.rankdir
  // default is 'TB' (top-to-bottom)
  const rawRank = (input.rankdir || input.direction || (input.options && input.options.rankdir) || 'TB');
  const rankdir = String(rawRank).toUpperCase();
  // allow specifying dagre separation params (nodesep / ranksep) via:
  // - input.nodesep, input.ranksep (top-level)
  // - input.options.nodesep, input.options.ranksep
  // defaults to 50px when not provided or invalid
  const nodesepRaw = (input.nodesep || (input.options && input.options.nodesep));
  const ranksepRaw = (input.ranksep || (input.options && input.options.ranksep));
  const nodesep = Number.isFinite(Number(nodesepRaw)) ? Number(nodesepRaw) : 50;
  const ranksep = Number.isFinite(Number(ranksepRaw)) ? Number(ranksepRaw) : 50;
    const nodes = input.nodes || [];
    const edges = input.edges || [];

    if (layout === 'dagre') {
      // 使用 dagre 来计算层次布局
      const dagre = require('dagre');
      const g = new dagre.graphlib.Graph();
  // pass configured rankdir and separation params to dagre (e.g. 'TB' or 'LR')
      g.setGraph({rankdir: rankdir, nodesep: nodesep, ranksep: ranksep});
      g.setDefaultEdgeLabel(function() { return {}; });

      nodes.forEach(n => g.setNode(n.id, {label: n.label || n.id, width: n.width || 100, height: n.height || 40}));
      edges.forEach(e => g.setEdge(e.source, e.target));

      dagre.layout(g);
      const positions = {};
      g.nodes().forEach(function(v) {
        const node = g.node(v);
        positions[v] = [node.x, node.y];
      });

      console.log(JSON.stringify({positions}));
      return;
    }

    if (layout === 'force') {
      // 使用 d3-force 计算力导向布局
      const d3 = require('d3-force');
      const simulation = d3.forceSimulation()
        .force('charge', d3.forceManyBody())
        .force('link', d3.forceLink(edges).id(d => d.id).distance(120))
        .force('center', d3.forceCenter(0, 0))
        .stop();

      // 初始化节点坐itions
      const d3nodes = nodes.map(n => ({id: n.id}));
      const d3edges = edges.map(e => ({source: e.source, target: e.target}));

      simulation.nodes(d3nodes);
      simulation.force('link').links(d3edges);

      // 运行固定步数
      for (let i = 0; i < 300; ++i) simulation.tick();

      const positions = {};
      d3nodes.forEach(n => positions[n.id] = [n.x || 0, n.y || 0]);
      console.log(JSON.stringify({positions}));
      return;
    }

    if (layout === 'circular') {
      const positions = {};
      const N = nodes.length;
      const R = 300;
      for (let i = 0; i < N; i++) {
        const angle = (i / N) * Math.PI * 2;
        positions[nodes[i].id] = [Math.cos(angle) * R, Math.sin(angle) * R];
      }
      console.log(JSON.stringify({positions}));
      return;
    }

    // default fallback: return simple grid
    const positions = {};
    const cols = Math.ceil(Math.sqrt(nodes.length));
    const spacing = 200;
    nodes.forEach((n, i) => {
      const r = Math.floor(i / cols);
      const c = i % cols;
      positions[n.id] = [c * spacing, r * spacing];
    });
    console.log(JSON.stringify({positions}));
  } catch (err) {
    console.error('ERROR', err && err.message);
    process.exit(1);
  }
}

main();
