/* Local Blender revision viewer. The controls below belong to this application,
 * not the original Lux3D delivery UI. Third-party library notices are embedded. */
(() => {
  'use strict';
  // Aliases belong to the exact verified local Three.js bundle prefix. The
  // builder refuses a different bundle hash instead of guessing these names.
  const T = { WebGLRenderer: Ho, ACESFilmicToneMapping: sa, PMREMGenerator: mr,
    RoomEnvironment: ec, LoadingManager: Ys, GLTFLoader: Xo, OrbitControls: qo,
    Box3: jt, Sphere: Kt, Scene: is, PerspectiveCamera: Tt, Vector3: F,
    MeshoptDecoder: Rf };
  const payload = JSON.parse(document.querySelector('#local-model-data').textContent);
  const requestedViews = payload.requestedViews;
  const focusConfig = payload.focusConfig;
  const stage = document.querySelector('#model-stage');
  const canvas = document.querySelector('#model-canvas');
  const status = document.querySelector('#load-status');
  const buttons = [...document.querySelectorAll('[data-view]')];
  const reset = document.querySelector('#reset-view');
  const scene = new T.Scene();
  const camera = new T.PerspectiveCamera(35, 1, .001, 100);
  let renderer, controls, environment, model, allSphere, currentView = 'overview';
  let bytes, downloadUrl, resizeObserver;
  const focuses = new Map();
  const setStatus = message => { status.textContent = message; };

  function meshWorldBox(object) {
    // Detail selection is a set of meshes, not subtrees. Child meshes excluded
    // by name must not leak back into bounds through Box3.setFromObject().
    const box = new T.Box3(), point = new T.Vector3();
    object.updateWorldMatrix(true, false);
    const positions = object.geometry?.attributes.position;
    if (!positions) return box;
    const expand = matrix => {
      for (let i = 0; i < positions.count; i++) {
        // Mesh/SkinnedMesh implement their own morph/skinning vertex evaluation.
        object.getVertexPosition(i, point);
        box.expandByPoint(point.applyMatrix4(matrix));
      }
    };
    if (object.isInstancedMesh) {
      if (object.morphTexture) throw new Error('Bake per-instance morph geometry before requesting a detail focus.');
      const instance = object.matrixWorld.clone();
      for (let i = 0; i < object.count; i++) {
        object.getMatrixAt(i, instance);
        expand(object.matrixWorld.clone().multiply(instance));
      }
    } else expand(object.matrixWorld);
    return box;
  }

  function addFocus(name, objects, direction) {
    if (!objects.length) return false;
    const box = new T.Box3();
    for (const object of objects) box.union(name === 'overview'
      ? new T.Box3().setFromObject(object, true) : meshWorldBox(object));
    const sphere = box.getBoundingSphere(new T.Sphere());
    if (!Number.isFinite(sphere.radius) || sphere.radius <= 0) return false;
    // Focus is derived from actual imported objects, never guessed coordinates.
    focuses.set(name, { box, sphere, direction: new T.Vector3(...direction).normalize(),
      objectNames: objects.map(object => object.name) });
    return true;
  }

  function showView(name) {
    const focus = focuses.get(name);
    if (!focus) return;
    currentView = name;
    resize();
    const vertical = camera.fov * Math.PI / 360;
    const horizontal = Math.atan(Math.tan(vertical) * camera.aspect);
    const padding = name === 'overview' ? 1.035 : 1.12;
    const distance = focus.sphere.radius / Math.sin(Math.min(vertical, horizontal)) * padding;
    controls.target.copy(focus.sphere.center);
    camera.position.copy(focus.sphere.center).addScaledVector(focus.direction, distance);
    camera.near = Math.max(.00005, focus.sphere.radius / 1000);
    camera.far = Math.max(allSphere.radius * 50, distance * 10);
    controls.minDistance = Math.max(.002, focus.sphere.radius * .7);
    controls.maxDistance = Math.max(distance * 8, allSphere.radius * 8);
    camera.updateProjectionMatrix();
    controls.update();
    stage.dataset.activeView = name;
    stage.dataset.focusObjectNames = JSON.stringify(focus.objectNames);
    stage.dataset.focusBounds = JSON.stringify({ min: focus.box.min.toArray(), max: focus.box.max.toArray() });
    for (const button of buttons) button.setAttribute('aria-pressed', String(button.dataset.view === name));
  }

  function resize() {
    if (!renderer) return;
    const width = Math.max(1, stage.clientWidth), height = Math.max(1, stage.clientHeight);
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
  }

  function render() {
    controls?.update();
    renderer.render(scene, camera);
    if (model) {
      stage.dataset.previewState = 'ready';
      document.querySelector('#loading-overlay').hidden = true;
    }
  }

  async function start() {
    stage.dataset.previewState = 'loading';
    try {
      bytes = Uint8Array.from(atob(payload.modelBase64), character => character.charCodeAt(0));
      renderer = new T.WebGLRenderer({ canvas, antialias: true, alpha: true });
      renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
      renderer.setClearColor(0x000000, 0);
      renderer.toneMapping = T.ACESFilmicToneMapping;
      const pmrem = new T.PMREMGenerator(renderer), room = new T.RoomEnvironment();
      environment = pmrem.fromScene(room);
      room.dispose(); pmrem.dispose();
      scene.environment = environment.texture;
      const manager = new T.LoadingManager();
      manager.setURLModifier(url => {
        if (url.startsWith('blob:') || url.startsWith('data:')) return url;
        throw new Error('Model contains a non-embedded resource.');
      });
      const loader = new T.GLTFLoader(manager).setMeshoptDecoder(T.MeshoptDecoder);
      const gltf = await loader.parseAsync(bytes.buffer, '');
      model = gltf.scene;
      scene.add(model);
      const meshObjects = [];
      model.traverse(object => { if (object.isMesh) meshObjects.push(object); });
      if (!meshObjects.length) throw new Error('Model has no renderable mesh.');
      const allBox = new T.Box3().setFromObject(model, true);
      allSphere = allBox.getBoundingSphere(new T.Sphere());
      if (!Number.isFinite(allSphere.radius) || allSphere.radius <= 0) throw new Error('Invalid model bounds.');
      // Controls capture only the canvas. All buttons are outside it in a sibling
      // toolbar, so a real mouse click reaches the button rather than OrbitControls.
      controls = new T.OrbitControls(camera, canvas);
      controls.enableDamping = false;
      controls.addEventListener('change', () => {
        stage.dataset.interactions = String(Number(stage.dataset.interactions || 0) + 1);
      });
      canvas.addEventListener('wheel', event => event.preventDefault(), { passive: false });
      if (!Array.isArray(requestedViews) || requestedViews[0] !== 'overview'
          || new Set(requestedViews).size !== requestedViews.length
          || !focusConfig || requestedViews.some(name => !Object.hasOwn(focusConfig, name)))
        throw new Error('Invalid requested view configuration.');
      // Prefix matching tolerates GLTFLoader's punctuation removal. Each named
      // group must match real meshes; absence leaves the requested view disabled.
      const normalized = name => name.normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]/gu, '');
      const groupCounts = {};
      for (const name of requestedViews) {
        const spec = focusConfig[name];
        if (name === 'overview') { addFocus(name, [model], spec.direction); continue; }
        const exclusions = (spec.excludeContains || []).map(normalized);
        const eligible = meshObjects.filter(object => !exclusions.some(part => normalized(object.name).includes(part)));
        const groups = spec.groups.map(group => ({ name: group.name,
          objects: eligible.filter(object => group.prefixes.some(prefix => normalized(object.name).startsWith(normalized(prefix)))) }));
        groupCounts[name] = Object.fromEntries(groups.map(group => [group.name, group.objects.length]));
        if (groups.every(group => group.objects.length))
          addFocus(name, [...new Set(groups.flatMap(group => group.objects))], spec.direction);
      }
      for (const button of buttons) {
        button.disabled = !focuses.has(button.dataset.view);
        button.addEventListener('click', () => showView(button.dataset.view));
      }
      reset.disabled = false;
      reset.addEventListener('click', () => {
        showView(currentView);
        stage.dataset.resetCount = String(Number(stage.dataset.resetCount || 0) + 1);
      });
      stage.dataset.meshCount = String(meshObjects.length);
      stage.dataset.modelBounds = JSON.stringify({ min: allBox.min.toArray(), max: allBox.max.toArray() });
      stage.dataset.availableViews = JSON.stringify([...focuses.keys()]);
      stage.dataset.requestedViews = JSON.stringify(requestedViews);
      stage.dataset.revision = payload.revision || '';
      stage.dataset.focusGroupCounts = JSON.stringify(groupCounts);
      stage.dataset.modelSha256 = payload.sha256;
      resizeObserver = new ResizeObserver(resize);
      resizeObserver.observe(stage);
      showView('overview');
      setStatus(requestedViews.every(name => focuses.has(name))
        ? 'Model ready' : 'Model ready · Some detail views unavailable');
      renderer.setAnimationLoop(render);
      downloadUrl = URL.createObjectURL(new Blob([bytes], { type: 'model/gltf-binary' }));
      document.querySelector('#download-model').href = downloadUrl;
      document.querySelector('#download-model').removeAttribute('aria-disabled');
    } catch (error) {
      stage.dataset.previewState = 'error';
      stage.dataset.errorMessage = String(error.message || error);
      document.querySelector('#loading-overlay').textContent = 'Could not load the model. Open the accompanying scene.glb.';
      setStatus('Load failed');
      console.error('Local model preview failed:', error);
    }
  }

  window.addEventListener('pagehide', () => {
    renderer?.setAnimationLoop(null);
    resizeObserver?.disconnect();
    controls?.dispose();
    scene.traverse(object => {
      object.geometry?.dispose();
      const materials = Array.isArray(object.material) ? object.material : object.material ? [object.material] : [];
      for (const material of materials) {
        for (const value of Object.values(material)) if (value?.isTexture) value.dispose();
        material.dispose();
      }
    });
    environment?.dispose(); renderer?.dispose();
    if (downloadUrl) URL.revokeObjectURL(downloadUrl);
  });
  start();
})();
