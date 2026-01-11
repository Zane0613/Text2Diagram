#!/usr/bin/env node
// g6_layout_server.js
// 启动一个简单的 HTTP 服务，接受 POST /layout JSON 输入，返回 { positions: {id:[x,y]} }

const express = require('express');
const bodyParser = require('body-parser');

const app = express();
app.use(bodyParser.json({ limit: '5mb' }));

function computePositions(input) {
  const layout = (input.layout || 'dagre').toLowerCase();
  const nodes = input.nodes || [];
  const edges = input.edges || [];

  if (layout === 'dagre') {
    const dagre = require('dagre');
    const g = new dagre.graphlib.Graph();
    g.setGraph({rankdir: 'TB', nodesep: 50, ranksep: 50});
    g.setDefaultEdgeLabel(function() { return {}; });

    nodes.forEach(n => g.setNode(n.id, {label: n.label || n.id, width: n.width || 100, height: n.height || 40}));
    edges.forEach(e => g.setEdge(e.source, e.target));

    dagre.layout(g);
    const positions = {};
    g.nodes().forEach(function(v) {
      const node = g.node(v);
      positions[v] = [node.x, node.y];
    });

    return {positions};
  }

  if (layout === 'force') {
    const d3 = require('d3-force');
    const d3nodes = nodes.map(n => ({id: n.id}));
    const d3edges = edges.map(e => ({source: e.source, target: e.target}));

    const simulation = d3.forceSimulation()
      .force('charge', d3.forceManyBody())
      .force('link', d3.forceLink(d3edges).id(d => d.id).distance(120))
      .force('center', d3.forceCenter(0, 0))
      .stop();

    simulation.nodes(d3nodes);
    simulation.force('link').links(d3edges);

    for (let i = 0; i < 300; ++i) simulation.tick();

    const positions = {};
    d3nodes.forEach(n => positions[n.id] = [n.x || 0, n.y || 0]);
    return {positions};
  }

  if (layout === 'circular') {
    const positions = {};
    const N = nodes.length;
    const R = 300;
    for (let i = 0; i < N; i++) {
      const angle = (i / N) * Math.PI * 2;
      positions[nodes[i].id] = [Math.cos(angle) * R, Math.sin(angle) * R];
    }
    return {positions};
  }

  // fallback grid
  const positions = {};
  const cols = Math.ceil(Math.sqrt(nodes.length));
  const spacing = 200;
  nodes.forEach((n, i) => {
    const r = Math.floor(i / cols);
    const c = i % cols;
    positions[n.id] = [c * spacing, r * spacing];
  });
  return {positions};
}

app.post('/layout', (req, res) => {
  try {
    const input = req.body || {};
    const out = computePositions(input);
    res.json(out);
  } catch (e) {
    console.error('Layout error', e);
    res.status(500).json({error: e && e.message});
  }
});

const port = process.env.PORT || 3000;
app.listen(port, () => {
  console.log(`g6 layout server listening on port ${port}`);
});
