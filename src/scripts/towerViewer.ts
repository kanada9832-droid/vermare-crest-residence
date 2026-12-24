import type * as ThreeTypes from 'three';
import { gsap } from 'gsap';
import { PROJECT_MEDIA, STUDY_PRESETS, UI_COPY } from '../data/project';
import { getCurrentLang } from './i18n';

function supportsWebGL(): boolean {
  try {
    const canvas = document.createElement('canvas');
    const gl = canvas.getContext('webgl2') || canvas.getContext('webgl');
    return Boolean(gl);
  } catch {
    return false;
  }
}

export function initTowerViewer(): () => void {
  const section = document.getElementById('study');
  const viewport = document.getElementById('study-viewport');
  const mount = document.getElementById('study-canvas-mount');
  const fallbackImg = document.getElementById('study-fallback-img') as HTMLImageElement | null;
  const noteEl = document.getElementById('study-active-note');
  const modeLabelEl = document.getElementById('study-mode-label');
  const resetBtn = document.getElementById('study-reset-view');
  const presetBtns = Array.from(document.querySelectorAll<HTMLButtonElement>('[data-study-preset]'));

  if (!section || !viewport || !mount) return () => {};

  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let activePresetId: (typeof STUDY_PRESETS)[number]['id'] = 'tower';
  let threeLoaded = false;
  let disposed = false;
  let isVisible = false;
  let cameraTween: gsap.core.Tween | null = null;

  // Dynamic WebGL runtime handles (populated only when section nears viewport)
  let onPreset3D: ((presetId: (typeof STUDY_PRESETS)[number]['id']) => void) | null = null;
  let onKeyRotate3D: ((dx: number, dy: number) => void) | null = null;
  let setLoopRunning: ((run: boolean) => void) | null = null;
  let disposeThree: (() => void) | null = null;

  const setFallbackMode = () => {
    viewport.dataset.webgl = 'fallback';
    if (modeLabelEl) {
      modeLabelEl.dataset.en = UI_COPY.study.viewportFallbackRight.en;
      modeLabelEl.dataset.ru = UI_COPY.study.viewportFallbackRight.ru;
      modeLabelEl.textContent = UI_COPY.study.viewportFallbackRight[getCurrentLang()];
    }
  };

  const applyPresetUI = (presetId: (typeof STUDY_PRESETS)[number]['id']) => {
    activePresetId = presetId;
    const preset = STUDY_PRESETS.find((p) => p.id === presetId) ?? STUDY_PRESETS[0];
    presetBtns.forEach((btn) => {
      btn.setAttribute('aria-pressed', btn.dataset.studyPreset === preset.id ? 'true' : 'false');
    });
    if (noteEl) {
      noteEl.dataset.en = preset.note.en;
      noteEl.dataset.ru = preset.note.ru;
      noteEl.textContent = preset.note[getCurrentLang()];
    }
    if (fallbackImg) {
      fallbackImg.src = preset.fallbackSrc;
    }
    onPreset3D?.(preset.id);
  };

  const bootThreeScene = async () => {
    if (threeLoaded || disposed) return;
    threeLoaded = true;

    if (!supportsWebGL()) {
      setFallbackMode();
      return;
    }

    try {
      // Dynamic import: Three.js + MeshoptDecoder download lazily & early before user reaches #study
      const [THREE, { GLTFLoader }, { OrbitControls }, { RoomEnvironment }, { MeshoptDecoder }] = await Promise.all([
        import('three'),
        import('three/addons/loaders/GLTFLoader.js'),
        import('three/addons/controls/OrbitControls.js'),
        import('three/addons/environments/RoomEnvironment.js'),
        import('three/addons/libs/meshopt_decoder.module.js'),
      ]);

      if (disposed) return;

      const renderer = new THREE.WebGLRenderer({
        antialias: true,
        alpha: true,
        powerPreference: 'high-performance',
      });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.setSize(mount.clientWidth || 640, mount.clientHeight || 520);
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 0.86;
      renderer.outputColorSpace = THREE.SRGBColorSpace;
      mount.appendChild(renderer.domElement);

      const scene = new THREE.Scene();

      // Studio PBR Environment via PMREMGenerator (freed cleanly right after baking)
      const pmrem = new THREE.PMREMGenerator(renderer);
      const envRoom = new RoomEnvironment();
      const envRT = pmrem.fromScene(envRoom, 0.04);
      scene.environment = envRT.texture;
      scene.environmentIntensity = 0.44;
      envRoom.dispose();
      pmrem.dispose();

      // Architectural 3-Point Studio Lighting calibrated for warm bronze & honed travertine
      const keyLight = new THREE.DirectionalLight(0xffe0b8, 1.95);
      keyLight.position.set(4.5, 5.2, 4.8);
      const fillLight = new THREE.DirectionalLight(0x9fc2d9, 0.72);
      fillLight.position.set(-5.0, 2.8, 3.2);
      const rimLight = new THREE.DirectionalLight(0xffcf94, 1.45);
      rimLight.position.set(-2.5, 5.8, -5.2);
      const hemi = new THREE.HemisphereLight(0xcde2d8, 0x16221d, 0.35);
      scene.add(keyLight, fillLight, rimLight, hemi);

      const camera = new THREE.PerspectiveCamera(
        38,
        (mount.clientWidth || 640) / (mount.clientHeight || 520),
        0.05,
        80
      );
      const initial = STUDY_PRESETS.find((p) => p.id === activePresetId) ?? STUDY_PRESETS[0];
      camera.position.set(...initial.cameraPos);

      const controls = new OrbitControls(camera, renderer.domElement);
      controls.enableDamping = true;
      controls.dampingFactor = 0.06;
      controls.enableZoom = false; // Never capture vertical page scroll!
      controls.enablePan = false;
      controls.minPolarAngle = 0.25;
      controls.maxPolarAngle = Math.PI * 0.495;
      controls.autoRotate = !reducedMotion;
      controls.autoRotateSpeed = 0.48;
      controls.target.set(...initial.targetPos);
      controls.update();

      const onControlStart = () => {
        cameraTween?.kill();
        controls.autoRotate = false;
      };
      controls.addEventListener('start', onControlStart);

      // Load Meshopt-compressed Blender GLB (~375 KB)
      await MeshoptDecoder.ready;
      const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
      const gltf = await loader.loadAsync(PROJECT_MEDIA.modelGlb);
      if (disposed) {
        renderer.dispose();
        return;
      }

      const model = gltf.scene;
      model.traverse((child) => {
        if ((child as ThreeTypes.Mesh).isMesh) {
          const mesh = child as ThreeTypes.Mesh;
          mesh.matrixAutoUpdate = false;
          mesh.updateMatrix();
        }
      });
      scene.add(model);

      // Soft contact shadow disc under podium base
      const shadowCanvas = document.createElement('canvas');
      shadowCanvas.width = 128;
      shadowCanvas.height = 128;
      const sctx = shadowCanvas.getContext('2d');
      if (sctx) {
        const g = sctx.createRadialGradient(64, 64, 6, 64, 64, 64);
        g.addColorStop(0, 'rgba(0, 0, 0, 0.65)');
        g.addColorStop(1, 'rgba(0, 0, 0, 0)');
        sctx.fillStyle = g;
        sctx.fillRect(0, 0, 128, 128);
      }
      const shadowTex = new THREE.CanvasTexture(shadowCanvas);
      shadowTex.colorSpace = THREE.SRGBColorSpace;
      const shadowPlane = new THREE.Mesh(
        new THREE.PlaneGeometry(2.6, 2.0),
        new THREE.MeshBasicMaterial({ map: shadowTex, transparent: true, depthWrite: false })
      );
      shadowPlane.rotation.x = -Math.PI / 2;
      shadowPlane.position.y = -0.005;
      scene.add(shadowPlane);

      await renderer.compileAsync(scene, camera);
      if (disposed) return;

      viewport.dataset.webgl = 'ready';

      // Smooth camera transition between Tower / Crown / Podium presets
      onPreset3D = (presetId) => {
        const p = STUDY_PRESETS.find((item) => item.id === presetId) ?? STUDY_PRESETS[0];
        cameraTween?.kill();
        if (reducedMotion) {
          camera.position.set(...p.cameraPos);
          controls.target.set(...p.targetPos);
          controls.update();
          renderer.render(scene, camera);
          return;
        }
        const state = {
          cx: camera.position.x,
          cy: camera.position.y,
          cz: camera.position.z,
          tx: controls.target.x,
          ty: controls.target.y,
          tz: controls.target.z,
        };
        cameraTween = gsap.to(state, {
          cx: p.cameraPos[0],
          cy: p.cameraPos[1],
          cz: p.cameraPos[2],
          tx: p.targetPos[0],
          ty: p.targetPos[1],
          tz: p.targetPos[2],
          duration: 0.95,
          ease: 'power3.inOut',
          onUpdate: () => {
            camera.position.set(state.cx, state.cy, state.cz);
            controls.target.set(state.tx, state.ty, state.tz);
            controls.update();
          },
        });
      };

      // Keyboard arrow rotation when viewport is focused
      const offsetVec = new THREE.Vector3();
      const sph = new THREE.Spherical();
      onKeyRotate3D = (dTheta, dPhi) => {
        cameraTween?.kill();
        controls.autoRotate = false;
        offsetVec.copy(camera.position).sub(controls.target);
        sph.setFromVector3(offsetVec);
        sph.theta += dTheta;
        sph.phi = Math.max(controls.minPolarAngle, Math.min(controls.maxPolarAngle, sph.phi + dPhi));
        offsetVec.setFromSpherical(sph);
        camera.position.copy(controls.target).add(offsetVec);
        controls.update();
      };

      const renderFrame = () => {
        controls.update();
        renderer.render(scene, camera);
      };

      setLoopRunning = (run: boolean) => {
        renderer.setAnimationLoop(run ? renderFrame : null);
      };

      if (isVisible && !document.hidden) {
        setLoopRunning(true);
      } else {
        renderer.render(scene, camera);
      }

      // Responsive ResizeObserver
      const ro = new ResizeObserver(() => {
        const w = mount.clientWidth;
        const h = mount.clientHeight;
        if (w > 0 && h > 0) {
          camera.aspect = w / h;
          camera.updateProjectionMatrix();
          renderer.setSize(w, h);
          renderer.render(scene, camera);
        }
      });
      ro.observe(mount);

      const onVisibility = () => {
        setLoopRunning?.(isVisible && !document.hidden);
      };
      document.addEventListener('visibilitychange', onVisibility);

      disposeThree = () => {
        cameraTween?.kill();
        renderer.setAnimationLoop(null);
        ro.disconnect();
        document.removeEventListener('visibilitychange', onVisibility);
        controls.removeEventListener('start', onControlStart);
        controls.dispose();
        scene.traverse((obj) => {
          const m = obj as ThreeTypes.Mesh;
          if (m.geometry) m.geometry.dispose();
          if (m.material) {
            const arr = (Array.isArray(m.material) ? m.material : [m.material]) as ThreeTypes.Material[];
            arr.forEach((mat: ThreeTypes.Material) => {
              Object.values(mat).forEach((v) => {
                if (v && typeof v === 'object' && 'isTexture' in v) {
                  (v as ThreeTypes.Texture).dispose();
                }
              });
              mat.dispose();
            });
          }
        });
        envRT.dispose();
        shadowTex.dispose();
        renderer.dispose();
        renderer.domElement.remove();
      };
    } catch {
      setFallbackMode();
    }
  };

  // Preload Three.js & compact 375 KB GLB well ahead of reaching #study (and during idle)
  const loadObserver = new IntersectionObserver(
    (entries) => {
      if (entries.some((e) => e.isIntersecting)) {
        void bootThreeScene();
        loadObserver.disconnect();
      }
    },
    { rootMargin: '1600px 0px' }
  );
  loadObserver.observe(section);

  const idleWarmupTimer = window.setTimeout(() => {
    if (!threeLoaded && !disposed) {
      void bootThreeScene();
      loadObserver.disconnect();
    }
  }, 2200);

  const visObserver = new IntersectionObserver(
    (entries) => {
      isVisible = entries.some((e) => e.isIntersecting);
      setLoopRunning?.(isVisible && !document.hidden);
    },
    { threshold: 0.02 }
  );
  visObserver.observe(section);

  // Preset buttons + Reset view + Keyboard arrows
  const cleanups: Array<() => void> = [];
  presetBtns.forEach((btn) => {
    const onClick = () => {
      const id = btn.dataset.studyPreset as (typeof STUDY_PRESETS)[number]['id'];
      if (id) applyPresetUI(id);
    };
    btn.addEventListener('click', onClick);
    cleanups.push(() => btn.removeEventListener('click', onClick));
  });

  const onReset = () => applyPresetUI('tower');
  resetBtn?.addEventListener('click', onReset);

  const onKeyDown = (e: KeyboardEvent) => {
    if (!onKeyRotate3D) return;
    if (e.key === 'ArrowLeft') {
      e.preventDefault();
      onKeyRotate3D(-0.18, 0);
    } else if (e.key === 'ArrowRight') {
      e.preventDefault();
      onKeyRotate3D(0.18, 0);
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      onKeyRotate3D(0, -0.1);
    } else if (e.key === 'ArrowDown') {
      e.preventDefault();
      onKeyRotate3D(0, 0.1);
    }
  };
  viewport.addEventListener('keydown', onKeyDown);

  return () => {
    disposed = true;
    window.clearTimeout(idleWarmupTimer);
    loadObserver.disconnect();
    visObserver.disconnect();
    cleanups.forEach((off) => off());
    resetBtn?.removeEventListener('click', onReset);
    viewport.removeEventListener('keydown', onKeyDown);
    disposeThree?.();
  };
}
