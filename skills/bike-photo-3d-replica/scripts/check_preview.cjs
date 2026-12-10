#!/usr/bin/env node
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { pathToFileURL } = require('node:url');
const { parseArgs } = require('node:util');
let args;
try {
  args = parseArgs({options:{help:{type:'boolean'},preview:{type:'string'},
    'output-dir':{type:'string'},'node-modules':{type:'string'},chromium:{type:'string'}},strict:true}).values;
} catch(error) { console.error(error.message); process.exit(2); }
if (args.help || !args.preview || !args['output-dir']) {
  console.log('Usage: node check_preview.cjs --preview preview.html --output-dir NEW_QA_DIR [--node-modules EXISTING_NODE_MODULES] [--chromium EXISTING_CHROMIUM]');
  console.log('Node 18+; existing playwright-core and pngjs. No install/network. Fresh headless browser only.');
  console.log('Checks actual model pixels, every requested focus, real orbit/zoom/mouse reset; failures retain a report and exit nonzero.');
  process.exit(args.help ? 0 : 2);
}
const source = path.resolve(args.preview), output = path.resolve(args['output-dir']);
let chromium, PNG;
const digest = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const report = { schema: 'bike-photo-3d.local-preview-check/v1', startedAt: new Date().toISOString(),
  source, status: 'running', scope: 'Actual browser behavior, not dimensional or visual-likeness certification.',
  browserMode: 'fresh-headless-process', externalNetworkAllowed: false, pageFileModified: false,
  modes: [], screenshots: [], pageErrors: [], consoleErrors: [], warnings: [], externalRequests: [] };
let browser, page, createdOutput = false;

function executablePath() {
  const configured = args.chromium && path.resolve(args.chromium);
  if (configured) {
    if (!fs.existsSync(configured)) throw new Error('Explicit Chromium executable does not exist: '+configured);
    return configured;
  }
  const standard = chromium.executablePath();
  if (fs.existsSync(standard)) return standard;
  throw new Error('Playwright Chromium is absent. Provide --chromium with an existing compatible executable; no installation attempted.');
}
function dependency(name) {
  try { return require(args['node-modules'] ? path.join(path.resolve(args['node-modules']),name) : name); }
  catch(error) { throw new Error(`Cannot load existing ${name}; provide --node-modules or standard Node module resolution. No installation attempted. ${error.message}`); }
}

function difference(before, after) {
  const a = PNG.sync.read(before), b = PNG.sync.read(after);
  if (a.width !== b.width || a.height !== b.height) throw new Error('Screenshot dimensions differ.');
  let changedPixels = 0, total = 0;
  for (let i = 0; i < a.data.length; i += 4) {
    let maximum = 0;
    for (let c = 0; c < 3; c++) { const d = Math.abs(a.data[i+c] - b.data[i+c]); maximum = Math.max(maximum,d); total += d; }
    if (maximum > 8) changedPixels++;
  }
  return { width: a.width, height: a.height, changedPixels,
    changedFraction: changedPixels/(a.width*a.height), meanAbsoluteChannelDifference: total/(a.width*a.height*3) };
}
async function frames() { await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))); }
async function state() {
  return page.locator('#model-stage').evaluate(stage => ({ state: stage.dataset.previewState,
    activeView: stage.dataset.activeView, interactions: Number(stage.dataset.interactions || 0),
    resetCount: Number(stage.dataset.resetCount || 0), meshCount: Number(stage.dataset.meshCount || 0),
    focusNames: JSON.parse(stage.dataset.focusObjectNames || '[]'),
    focusBounds: JSON.parse(stage.dataset.focusBounds || 'null'),
    modelBounds: JSON.parse(stage.dataset.modelBounds || 'null'),
    availableViews: JSON.parse(stage.dataset.availableViews || '[]'),
    requestedViews: JSON.parse(stage.dataset.requestedViews || 'null'),
    focusGroupCounts: JSON.parse(stage.dataset.focusGroupCounts || 'null'),
    revision: stage.dataset.revision || null, modelSha256: stage.dataset.modelSha256 }));
}
async function waitInteraction(previous) {
  await page.waitForFunction(before => Number(document.querySelector('#model-stage').dataset.interactions || 0) > before,
    previous, { timeout: 12000 });
  await frames();
}
async function shot(name, canvas = true) {
  const target = path.join(output, name);
  const bytes = canvas ? await page.locator('#model-canvas').screenshot({ path: target }) : await page.screenshot({ path: target });
  report.screenshots.push(target); return { bytes, path: target, sha256: digest(bytes) };
}
async function modelPixels() {
  return page.locator('#model-canvas').evaluate(canvas => new Promise(resolve => requestAnimationFrame(() => {
    const gl = canvas.getContext('webgl2') || canvas.getContext('webgl');
    if (!gl) { resolve({ available: false }); return; }
    const pixels = new Uint8Array(canvas.width * canvas.height * 4);
    gl.readPixels(0,0,canvas.width,canvas.height,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
    let visible = 0;
    for (let i=3;i<pixels.length;i+=4) if (pixels[i]>8) visible++;
    resolve({ available: true, contextLost: gl.isContextLost(), width: canvas.width, height: canvas.height,
      nonTransparentPixels: visible, alphaCoverage: visible/(canvas.width*canvas.height), version: gl.getParameter(gl.VERSION) });
  })));
}

async function testMode(mode, index) {
  const result = { mode, status: 'running' }; report.modes.push(result);
  const button = page.locator(`[data-view="${mode}"]`);
  if (await button.isDisabled()) throw new Error(`Requested focus mode is unavailable: ${mode}`);
  await button.click();
  await page.waitForFunction(mode => document.querySelector('#model-stage').dataset.activeView === mode, mode);
  const canvas = page.locator('#model-canvas');
  await canvas.evaluate(element => element.scrollIntoView({ block: 'center', behavior: 'instant' }));
  await frames();
  result.loadedState = await state();
  if (!result.loadedState.focusNames.length) throw new Error(`No actual object names in focus ${mode}.`);
  const names=result.loadedState.focusNames;
  const normalized=name=>name.normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]/gu,'');
  const normalizedNames=names.map(normalized);
  if (mode !== 'overview') {
    const spec=report.payload.focusConfig[mode],groups=spec.groups;
    const matches=(name,group)=>group.prefixes.some(prefix=>name.startsWith(normalized(prefix)));
    result.componentGroupMatches=Object.fromEntries(groups.map(group=>
      [group.name,normalizedNames.filter(name=>matches(name,group)).length]));
    if(groups.some(group=>!result.componentGroupMatches[group.name]) ||
       normalizedNames.some(name=>!groups.some(group=>matches(name,group))) ||
       normalizedNames.some(name=>(spec.excludeContains||[]).some(part=>name.includes(normalized(part)))))
      throw new Error(`Focus ${mode} does not match all of its requested selector groups.`);
    for (let axis=0;axis<3;axis++) {
      if (result.loadedState.focusBounds.min[axis] < result.loadedState.modelBounds.min[axis]-1e-5 ||
          result.loadedState.focusBounds.max[axis] > result.loadedState.modelBounds.max[axis]+1e-5)
        throw new Error(`Focus bounds leave the actual model bounds: ${mode}`);
    }
    const extent=box=>Math.hypot(...box.max.map((value,i)=>value-box.min[i]));
    const focusExtent=extent(result.loadedState.focusBounds),fullExtent=extent(result.loadedState.modelBounds);
    if (focusExtent >= fullExtent*(spec.maxExtentFraction||.8)) throw new Error(`Detail focus is not specific to the requested component: ${mode}`);
  }
  result.canvas = await modelPixels();
  if (!result.canvas.available || result.canvas.contextLost || result.canvas.nonTransparentPixels < 100)
    throw new Error(`No actual rendered model pixels in ${mode}.`);
  const prefix = `${String(index+1).padStart(2,'0')}-${mode}`;
  const loaded = await shot(prefix+'-loaded.png');
  result.loadedScreenshot = loaded.path;
  const box = await canvas.boundingBox(), x=box.x+box.width*.5, y=box.y+box.height*.45;
  const beforeRotate = await state();
  await page.mouse.move(x,y); await page.mouse.down();
  await page.mouse.move(x+100,y+30,{steps:12}); await page.mouse.up();
  await waitInteraction(beforeRotate.interactions);
  const rotated = await shot(prefix+'-rotated.png');
  result.orbit = { before: beforeRotate.interactions, after:(await state()).interactions,
    imageChange:difference(loaded.bytes,rotated.bytes), screenshot:rotated.path };
  if (result.orbit.imageChange.changedPixels <= 30) throw new Error(`No visible rotation in ${mode}.`);
  const beforeZoom=await state(), beforeScroll=await page.evaluate(()=>scrollY);
  await page.mouse.move(x,y); await page.mouse.wheel(0,-260);
  await waitInteraction(beforeZoom.interactions);
  const zoomed=await shot(prefix+'-zoomed.png');
  result.zoom={before:beforeZoom.interactions,after:(await state()).interactions,
    imageChange:difference(rotated.bytes,zoomed.bytes),screenshot:zoomed.path,
    pageScrollDelta:(await page.evaluate(()=>scrollY))-beforeScroll};
  if (result.zoom.imageChange.changedPixels<=30 || Math.abs(result.zoom.pageScrollDelta)>2)
    throw new Error(`Wheel zoom did not work inside model canvas: ${mode}`);
  const beforeReset=await state();
  // This MUST be a real mouse click. No keyboard fallback or DOM click dispatch.
  await page.locator('#reset-view').click();
  await waitInteraction(beforeReset.interactions);
  await canvas.evaluate(element=>element.scrollIntoView({block:'center',behavior:'instant'}));
  await frames();
  const afterReset=await state(), restored=await shot(prefix+'-mouse-reset.png');
  result.reset={modality:'actual-mouse-click',before:beforeReset,after:afterReset,
    imageChangeFromZoomed:difference(zoomed.bytes,restored.bytes),
    differenceFromLoaded:difference(loaded.bytes,restored.bytes),screenshot:restored.path};
  if (afterReset.resetCount!==beforeReset.resetCount+1 || afterReset.activeView!==mode ||
      result.reset.imageChangeFromZoomed.changedPixels<=30)
    throw new Error(`Mouse reset failed for ${mode}.`);
  // Stable deterministic view should return to the loaded framing, allowing AA.
  if (result.reset.differenceFromLoaded.changedFraction>.01)
    throw new Error(`Reset did not restore the selected framing: ${mode}`);
  result.status='passed';
}

async function main() {
  if (fs.existsSync(output)) throw new Error('QA output directory already exists; earlier checks are preserved.');
  fs.mkdirSync(output,{recursive:true});createdOutput=true;
  if (!fs.statSync(source).isFile()) throw new Error('Preview input is not a regular file.');
  ({chromium}=dependency('playwright-core'));
  ({PNG}=dependency('pngjs'));
  report.sourceSha256=digest(fs.readFileSync(source));
  report.chromiumExecutable=executablePath();
  browser=await chromium.launch({headless:true,executablePath:report.chromiumExecutable,
    args:['--use-angle=swiftshader','--enable-unsafe-swiftshader'],timeout:30000});
  report.browserVersion=browser.version();
  const context=await browser.newContext({viewport:{width:1440,height:1100},deviceScaleFactor:1,reducedMotion:'reduce',acceptDownloads:false});
  await context.setOffline(true);
  await context.route('**/*',async route=>{
    const url=route.request().url();
    if (/^(https?|wss?):/i.test(url)) {const parsed=new URL(url);report.externalRequests.push(parsed.origin+parsed.pathname);await route.abort();}
    else await route.continue();
  });
  page=await context.newPage();
  page.on('pageerror',e=>report.pageErrors.push(String(e.message)));
  page.on('console',m=>{if(m.type()==='error')report.consoleErrors.push(m.text());else if(m.type()==='warning')report.warnings.push(m.text());});
  await page.goto(pathToFileURL(source).href,{waitUntil:'load',timeout:60000});
  await page.waitForFunction(()=>['ready','error'].includes(document.querySelector('#model-stage')?.dataset.previewState),null,{timeout:60000});
  if ((await state()).state!=='ready') throw new Error('The local model viewer reported a load error.');
  report.header={title:await page.title(),heading:await page.locator('h1').textContent(),
    provenanceBadge:await page.locator('.local-badge').textContent(),status:await page.locator('#load-status').textContent()};
  if (!report.header.provenanceBadge.includes('本地 Blender'))throw new Error('Local provenance label is missing.');
  if (await page.locator('#lux3d-data').count())throw new Error('Unexpected cloud task delivery markup in local preview.');
  report.payload=await page.locator('#local-model-data').evaluate(async el=>{
    const p=JSON.parse(el.textContent);return {schema:p.schema,title:p.title,revision:p.revision||null,
      requestedViews:p.requestedViews,focusConfig:p.focusConfig,provenance:p.provenance,sha256:p.sha256,
      embeddedModelSha256:Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',
        Uint8Array.from(atob(p.modelBase64),character=>character.charCodeAt(0))))).map(byte=>byte.toString(16).padStart(2,'0')).join('')};
  });
  if (report.payload.schema!=='bike-photo-3d.local-preview-data/v1')throw new Error('Unexpected local payload schema.');
  if(report.payload.embeddedModelSha256!==report.payload.sha256)throw new Error('Embedded model bytes do not match the declared hash.');
  if (report.payload.title!==report.header.title || report.payload.title!==report.header.heading)
    throw new Error('Page title and visible heading must match the recorded local title.');
  const requested=report.payload.requestedViews;
  const known=Object.keys(report.payload.focusConfig||{});
  if(!Array.isArray(requested) || requested[0]!=='overview' || new Set(requested).size!==requested.length ||
     requested.some(mode=>!/^[a-z][a-z0-9_-]{0,47}$/.test(mode)||!known.includes(mode)))throw new Error('Invalid requested view configuration.');
  const buttons=await page.locator('[data-view]').evaluateAll(elements=>elements.map(element=>element.dataset.view));
  if(JSON.stringify(buttons)!==JSON.stringify(requested))throw new Error('Visible view buttons do not match the requested modes.');
  const initial=await state();
  report.initialState=initial;
  report.requestedViews=requested;
  if(JSON.stringify(initial.availableViews)!==JSON.stringify(requested))
    throw new Error('Requested model-derived views are missing or in a different order: '+
      requested.filter(mode=>!initial.availableViews.includes(mode)).join(', '));
  if(initial.modelSha256!==report.payload.sha256 ||
     (report.payload.revision && initial.revision!==report.payload.revision))
    throw new Error('Loaded model identity/revision does not match the payload.');
  if(initial.requestedViews && JSON.stringify(initial.requestedViews)!==JSON.stringify(requested))
    throw new Error('Viewer runtime requested modes differ from the payload.');
  report.headerScreenshot=(await shot('00-header-and-loaded-model.png',false)).path;
  for(const [index,mode] of requested.entries())await testMode(mode,index);
  await page.locator('#view-overview').click();
  await page.waitForFunction(()=>document.querySelector('#model-stage').dataset.activeView==='overview');
  report.returnToOverview=await state();
  if (report.pageErrors.length||report.consoleErrors.length||report.externalRequests.length)
    throw new Error('Page errors or external requests were observed; inspect report.');
  report.sourceSha256After=digest(fs.readFileSync(source));
  if(report.sourceSha256After!==report.sourceSha256)throw new Error('Source HTML changed during QA.');
  report.status='passed';
}

(async()=>{
  try{await main();}
  catch(error){report.status='failed';report.error=String(error.stack||error);process.exitCode=1;
    if(page&&createdOutput){try{await page.screenshot({path:path.join(output,'failure-viewport.png')});}catch{}}}
  finally{
    if(browser){try{await browser.close();}catch(e){report.browserCloseError=String(e);}}
    report.completedAt=new Date().toISOString();
    if(createdOutput)fs.writeFileSync(path.join(output,'local-preview-check.json'),JSON.stringify(report,null,2)+'\n');
    console.log(JSON.stringify({status:report.status,modesTested:report.modes.length,
      result:createdOutput?path.join(output,'local-preview-check.json'):null,error:report.error||null},null,2));
  }
})();
