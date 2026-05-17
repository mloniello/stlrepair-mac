/**
 * 3D STL viewer with orbit controls, pan, zoom, and wireframe toggle.
 */

import { Canvas } from "@react-three/fiber";
import { OrbitControls, Center, PerspectiveCamera } from "@react-three/drei";
import { Suspense, useEffect, useMemo, useState } from "react";
import * as THREE from "three";
import { STLLoader } from "three-stdlib";

interface MeshViewerProps {
  url: string | null;
  wireframe: boolean;
  label?: string;
  color?: string;
}

function StlMesh({
  url,
  wireframe,
  color = "#5b8def",
}: {
  url: string;
  wireframe: boolean;
  color?: string;
}) {
  const [geometry, setGeometry] = useState<THREE.BufferGeometry | null>(null);

  useEffect(() => {
    let cancelled = false;
    const loader = new STLLoader();
    loader.load(
      url,
      (geo) => {
        if (!cancelled) {
          geo.computeVertexNormals();
          geo.center();
          setGeometry(geo);
        }
      },
      undefined,
      () => {
        if (!cancelled) setGeometry(null);
      }
    );
    return () => {
      cancelled = true;
    };
  }, [url]);

  const material = useMemo(
    () =>
      new THREE.MeshStandardMaterial({
        color,
        wireframe,
        metalness: 0.1,
        roughness: 0.6,
        side: THREE.DoubleSide,
      }),
    [color, wireframe]
  );

  if (!geometry) return null;

  return (
    <mesh geometry={geometry} material={material} castShadow receiveShadow />
  );
}

export default function MeshViewer({
  url,
  wireframe,
  label,
  color,
}: MeshViewerProps) {
  return (
    <div className="viewport-pane">
      {label && <span className="viewport-label">{label}</span>}
      {!url ? (
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            height: "100%",
            color: "var(--text-secondary)",
          }}
        >
          No mesh loaded
        </div>
      ) : (
        <Canvas shadows style={{ width: "100%", height: "100%" }}>
          <PerspectiveCamera makeDefault position={[80, 80, 80]} fov={45} />
          <ambientLight intensity={0.4} />
          <directionalLight position={[50, 80, 50]} intensity={1} castShadow />
          <directionalLight position={[-40, -20, -30]} intensity={0.3} />
          <Suspense fallback={null}>
            <Center>
              <StlMesh url={url} wireframe={wireframe} color={color} />
            </Center>
          </Suspense>
          {/* Rotate (LMB), pan (RMB), zoom (scroll) */}
          <OrbitControls
            makeDefault
            enableDamping
            dampingFactor={0.08}
            minDistance={5}
            maxDistance={500}
          />
        </Canvas>
      )}
    </div>
  );
}
