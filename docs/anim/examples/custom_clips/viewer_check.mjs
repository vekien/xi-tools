// Reads clips out of a DAT with XI Model Viewer's own parser and pose code, so the result doesn't rest on this folder's encoder alone.
// node viewer_check.mjs <xi-model-viewer folder> <file.DAT> [clip,clip]      prints every motion; with clips named, writes their joint positions to <file>.pose.json
import fs from 'fs';
import path from 'path';
import {pathToFileURL} from 'url';
const [viewer, file, clips = ''] = process.argv.slice(2); const js = f => pathToFileURL(path.resolve(viewer, 'ui/js', f)).href;
const {parseEntity, groupAnimations} = await import(js('dat.js')); const {SkeletonPose} = await import(js('pose.js'));
const b = fs.readFileSync(file), e = parseEntity(b.buffer.slice(b.byteOffset, b.byteOffset+b.length), path.basename(file)), out = {};
for (const g of groupAnimations(e.animations)) {
  console.log(g.id, g.clip.numFrames, 'frames, length', g.clip.lengthInFrames);
  if (clips.split(',').includes(g.id)) { const p = new SkeletonPose(e.skeleton); out[g.id] = []; for (let t = 0; t < g.clip.numFrames; t++) { p.evaluate(g.clip, t); out[g.id].push(p.trans.map(x => [...x])); } }
}
if (clips) fs.writeFileSync(file.replace(/\.DAT$/i, '')+'.pose.json', JSON.stringify(out));
