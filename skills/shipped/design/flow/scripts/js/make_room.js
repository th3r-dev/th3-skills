const P = __PARAMS__;
await figma.setCurrentPageAsync(await figma.getNodeByIdAsync(P.page));
const moved = [], skipped = [];
const vertical = P.dy != null;
for (const n of figma.currentPage.children) {
  if (vertical ? n.y < P.from_y : n.x < P.from_x) continue;
  if (!vertical && ((P.y_from != null && n.y < P.y_from) || (P.y_to != null && n.y >= P.y_to))) continue;
  if (n.type === 'CONNECTOR') { skipped.push(n.id); continue; }
  if (vertical) n.y += P.dy; else n.x += P.dx;
  moved.push(n.id);
}
let label = null;
if (P.label && !vertical) {
  label = await figma.getNodeByIdAsync(P.label);
  if (label) label.resize(label.width + P.dx, label.height);
}
return { moved: moved.length, connectorsFollowing: skipped.length, labelWidth: label ? Math.round(label.width) : null,
  next: skipped.length ? 'run redraw-connectors: moved connectors keep their old route' : null };
