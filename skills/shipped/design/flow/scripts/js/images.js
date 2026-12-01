const P = __PARAMS__;
await figma.setCurrentPageAsync(await figma.getNodeByIdAsync(P.page));
const root = await figma.getNodeByIdAsync(P.root);
if (!root) return { error: 'root not found: ' + P.root };
const hashes = {};
const out = { filled: 0, missing: [], mutatedNodeIds: [] };
for (const n of [root, ...root.findAll(n => 'fills' in n)]) {
  let d;
  try { d = JSON.parse(n.getSharedPluginData('builder', 'data') || '{}'); } catch (e) { continue; }
  if (!d?.image) continue;
  const img = P.images[d.image];
  if (!img) { out.missing.push(d.image); continue; }
  hashes[d.image] = hashes[d.image] || figma.createImage(figma.base64Decode(img.b64)).hash;
  n.fills = [{ type: 'IMAGE', scaleMode: img.scaleMode || 'FILL', imageHash: hashes[d.image] }];
  out.filled++;
  out.mutatedNodeIds.push(n.id);
}
return out;
