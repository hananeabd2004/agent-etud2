"use client";

import { useMemo, useRef, useState } from "react";
import {
  Brain,
  Upload,
  FileText,
  Sparkles,
  Network,
  X,
  Download,
  ZoomIn,
  ZoomOut,
  RotateCcw,
  Maximize2,
  Minimize2,
  Image as ImageIcon,
  FileCode,
  FileJson,
  ChevronDown,
} from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

type MindNode = { label: string; children?: MindNode[] };

type MindMapResult = {
  id: number;
  title: string;
  content: { title?: string; root: MindNode };
};

type BranchTheme = {
  stroke: string;
  fill: string;
  border: string;
  text: string;
  badge: string;
};

const BRANCH_THEMES: BranchTheme[] = [
  {
    stroke: "#7C3AED",
    fill: "#F5F3FF",
    border: "#C4B5FD",
    text: "#4C1D95",
    badge: "#7C3AED",
  },
  {
    stroke: "#2563EB",
    fill: "#EFF6FF",
    border: "#93C5FD",
    text: "#1E3A8A",
    badge: "#2563EB",
  },
  {
    stroke: "#059669",
    fill: "#ECFDF5",
    border: "#6EE7B7",
    text: "#064E3B",
    badge: "#059669",
  },
  {
    stroke: "#D97706",
    fill: "#FFFBEB",
    border: "#FCD34D",
    text: "#78350F",
    badge: "#D97706",
  },
  {
    stroke: "#E11D48",
    fill: "#FFF1F2",
    border: "#FDA4AF",
    text: "#881337",
    badge: "#E11D48",
  },
  {
    stroke: "#0891B2",
    fill: "#ECFEFF",
    border: "#67E8F9",
    text: "#164E63",
    badge: "#0891B2",
  },
  {
    stroke: "#4F46E5",
    fill: "#EEF2FF",
    border: "#A5B4FC",
    text: "#312E81",
    badge: "#4F46E5",
  },
];

type LayoutNode = {
  id: string;
  lines: string[];
  depth: number;
  x: number;
  y: number;
  width: number;
  height: number;
  theme: BranchTheme;
  children: LayoutNode[];
};

function wrapLabel(label: string, maxChars = 24): string[] {
  const words = label.trim().split(/\s+/);
  const lines: string[] = [];
  let current = "";

  for (const word of words) {
    if (!current) {
      current = word;
    } else if ((current + " " + word).length <= maxChars) {
      current += " " + word;
    } else {
      lines.push(current);
      current = word;
    }
  }
  if (current) lines.push(current);
  return lines.length > 0 ? lines : [label];
}

function computeMindMapLayout(root: MindNode): {
  rootNode: LayoutNode;
  width: number;
  height: number;
} {
  const PADDING_X = 48;
  const PADDING_Y = 48;
  const LEVEL_GAP = 72;
  const VERTICAL_GAP = 16;

  type MeasureNode = {
    id: string;
    lines: string[];
    depth: number;
    width: number;
    height: number;
    subtreeHeight: number;
    theme: BranchTheme;
    children: MeasureNode[];
  };

  function measure(
    node: MindNode,
    depth: number,
    theme: BranchTheme,
    path: string,
  ): MeasureNode {
    const maxChars = depth === 0 ? 22 : depth === 1 ? 24 : 28;
    const lines = wrapLabel(node.label, maxChars);
    const longest = Math.max(...lines.map((l) => l.length), 6);

    const charWidth = depth === 0 ? 8.6 : depth === 1 ? 7.8 : 7.2;
    const lineHeight = depth === 0 ? 21 : 18;
    const padX = depth === 0 ? 40 : 30;
    const padY = depth === 0 ? 26 : 18;

    const width = Math.max(depth === 0 ? 170 : 130, Math.round(longest * charWidth + padX));
    const height = lines.length * lineHeight + padY;

    const rawChildren = node.children ?? [];
    const measuredChildren = rawChildren.map((child, idx) => {
      const childTheme =
        depth === 0
          ? BRANCH_THEMES[idx % BRANCH_THEMES.length]
          : theme;
      return measure(child, depth + 1, childTheme, `${path}-${idx}`);
    });

    const childrenTotalHeight =
      measuredChildren.length > 0
        ? measuredChildren.reduce((acc, c) => acc + c.subtreeHeight, 0) +
          VERTICAL_GAP * (measuredChildren.length - 1)
        : 0;

    return {
      id: path,
      lines,
      depth,
      width,
      height,
      subtreeHeight: Math.max(height, childrenTotalHeight),
      theme,
      children: measuredChildren,
    };
  }

  const measuredRoot = measure(root, 0, BRANCH_THEMES[0], "root");
  let maxRight = 0;

  function place(node: MeasureNode, x: number, topY: number): LayoutNode {
    const centerY = topY + node.subtreeHeight / 2;
    const nodeY = centerY - node.height / 2;
    maxRight = Math.max(maxRight, x + node.width);

    let cursorY = topY;
    const totalChildrenHeight =
      node.children.length > 0
        ? node.children.reduce((acc, c) => acc + c.subtreeHeight, 0) +
          VERTICAL_GAP * (node.children.length - 1)
        : 0;

    if (totalChildrenHeight < node.subtreeHeight) {
      cursorY += (node.subtreeHeight - totalChildrenHeight) / 2;
    }

    const placedChildren = node.children.map((child) => {
      const placed = place(child, x + node.width + LEVEL_GAP, cursorY);
      cursorY += child.subtreeHeight + VERTICAL_GAP;
      return placed;
    });

    return {
      id: node.id,
      lines: node.lines,
      depth: node.depth,
      x,
      y: nodeY,
      width: node.width,
      height: node.height,
      theme: node.theme,
      children: placedChildren,
    };
  }

  const placedRoot = place(measuredRoot, PADDING_X, PADDING_Y);

  return {
    rootNode: placedRoot,
    width: Math.max(720, maxRight + PADDING_X),
    height: Math.max(420, measuredRoot.subtreeHeight + PADDING_Y * 2),
  };
}

function renderEdges(node: LayoutNode): React.ReactNode[] {
  const elements: React.ReactNode[] = [];
  const startX = node.x + node.width;
  const startY = node.y + node.height / 2;

  for (const child of node.children) {
    const endX = child.x;
    const endY = child.y + child.height / 2;
    const midX = startX + (endX - startX) * 0.5;

    elements.push(
      <path
        key={`edge-${node.id}-${child.id}`}
        d={`M ${startX} ${startY} C ${midX} ${startY}, ${midX} ${endY}, ${endX} ${endY}`}
        fill="none"
        stroke={child.theme.stroke}
        strokeWidth={node.depth === 0 ? 3 : 2}
        strokeOpacity={node.depth === 0 ? 0.85 : 0.65}
      />,
    );

    elements.push(...renderEdges(child));
  }

  return elements;
}

function renderNodes(node: LayoutNode): React.ReactNode[] {
  const elements: React.ReactNode[] = [];
  const isRoot = node.depth === 0;
  const isBranch = node.depth === 1;
  const lineHeight = isRoot ? 21 : 18;
  const textBlockHeight = node.lines.length * lineHeight;
  const firstLineY =
    node.y + (node.height - textBlockHeight) / 2 + lineHeight * 0.76;

  elements.push(
    <g key={`node-${node.id}`}>
      {/* Ombre douce */}
      <rect
        x={node.x + 2}
        y={node.y + 3}
        width={node.width}
        height={node.height}
        rx={isRoot ? 16 : 11}
        fill="#0F172A"
        fillOpacity={0.07}
      />

      {/* Carte du nœud */}
      <rect
        x={node.x}
        y={node.y}
        width={node.width}
        height={node.height}
        rx={isRoot ? 16 : 11}
        fill={isRoot ? "#5B21B6" : isBranch ? node.theme.fill : "#FFFFFF"}
        stroke={isRoot ? "#4C1D95" : node.theme.border}
        strokeWidth={isRoot ? 2 : 1.6}
      />

      {/* Pastille de couleur à gauche pour les branches */}
      {!isRoot && (
        <rect
          x={node.x + 6}
          y={node.y + 8}
          width={4}
          height={Math.max(10, node.height - 16)}
          rx={2}
          fill={node.theme.badge}
        />
      )}

      {/* Texte */}
      <text
        x={isRoot ? node.x + node.width / 2 : node.x + 18}
        y={firstLineY}
        textAnchor={isRoot ? "middle" : "start"}
        fill={isRoot ? "#FFFFFF" : isBranch ? node.theme.text : "#1E293B"}
        fontFamily="system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
        fontSize={isRoot ? 15 : isBranch ? 13.5 : 12.5}
        fontWeight={isRoot ? 700 : isBranch ? 600 : 500}
      >
        {node.lines.map((line, i) => (
          <tspan
            key={i}
            x={isRoot ? node.x + node.width / 2 : node.x + 18}
            dy={i === 0 ? 0 : lineHeight}
          >
            {line}
          </tspan>
        ))}
      </text>
    </g>,
  );

  for (const child of node.children) {
    elements.push(...renderNodes(child));
  }

  return elements;
}

function mindNodeToMarkdown(node: MindNode, depth = 0): string {
  const indent = depth <= 1 ? "" : "  ".repeat(depth - 1);
  const prefix = depth === 0 ? "# " : depth === 1 ? "\n## " : `${indent}- `;
  const current = `${prefix}${node.label}\n`;
  const childrenMd = (node.children ?? [])
    .map((child) => mindNodeToMarkdown(child, depth + 1))
    .join("");
  return current + childrenMd;
}

function slugify(text: string): string {
  return (
    text
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "") || "carte-mentale"
  );
}

export default function MindmapsPage() {
  const [file, setFile] = useState<File | null>(null);
  const [text, setText] = useState("");
  const [levels, setLevels] = useState("3");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<MindMapResult | null>(null);

  const [zoom, setZoom] = useState(1);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [downloadMenuOpen, setDownloadMenuOpen] = useState(false);
  const svgRef = useRef<SVGSVGElement | null>(null);

  const layout = useMemo(() => {
    if (!result?.content?.root) return null;
    return computeMindMapLayout(result.content.root);
  }, [result]);

  const handleGenerate = async () => {
    if (!file && !text.trim()) {
      setMessage("Veuillez importer un fichier ou saisir un texte.");
      return;
    }

    setLoading(true);
    setMessage("");
    setResult(null);
    setZoom(1);

    try {
      const formData = new FormData();
      if (file) formData.append("file", file, file.name);
      else formData.append("text", text);
      formData.append("levels", levels);

      const response = await fetch("/api/agent/mindmap", {
        method: "POST",
        body: formData,
      });
      const data = await response.json();

      if (!response.ok) {
        setMessage(data.error ?? "Erreur lors de la génération.");
        return;
      }

      setResult(data);
    } catch {
      setMessage("Impossible de contacter le serveur.");
    } finally {
      setLoading(false);
    }
  };

  function triggerDownload(blob: Blob, filename: string) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  function getSerializedSvg(): string | null {
    const svgElement = svgRef.current;
    if (!svgElement) return null;
    const serializer = new XMLSerializer();
    let source = serializer.serializeToString(svgElement);
    if (!source.includes('xmlns="http://www.w3.org/2000/svg"')) {
      source = source.replace(
        "<svg",
        '<svg xmlns="http://www.w3.org/2000/svg"',
      );
    }
    return source;
  }

  function handleDownloadSvg() {
    if (!result) return;
    const source = getSerializedSvg();
    if (!source) return;
    const blob = new Blob([source], { type: "image/svg+xml;charset=utf-8" });
    triggerDownload(blob, `${slugify(result.title)}.svg`);
    setDownloadMenuOpen(false);
  }

  function handleDownloadPng() {
    if (!result || !layout) return;
    const source = getSerializedSvg();
    if (!source) return;

    const svgBlob = new Blob([source], {
      type: "image/svg+xml;charset=utf-8",
    });
    const url = URL.createObjectURL(svgBlob);
    const img = new window.Image();

    img.onload = () => {
      const scale = 2; // Haute résolution (Retina / impression)
      const canvas = document.createElement("canvas");
      canvas.width = layout.width * scale;
      canvas.height = layout.height * scale;

      const ctx = canvas.getContext("2d");
      if (ctx) {
        ctx.fillStyle = "#FFFFFF";
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.scale(scale, scale);
        ctx.drawImage(img, 0, 0, layout.width, layout.height);

        canvas.toBlob((pngBlob) => {
          if (pngBlob) {
            triggerDownload(pngBlob, `${slugify(result.title)}.png`);
          }
        }, "image/png");
      }
      URL.revokeObjectURL(url);
    };

    img.src = url;
    setDownloadMenuOpen(false);
  }

  function handleDownloadMarkdown() {
    if (!result?.content?.root) return;
    const md = mindNodeToMarkdown(result.content.root);
    const blob = new Blob([md], { type: "text/markdown;charset=utf-8" });
    triggerDownload(blob, `${slugify(result.title)}.md`);
    setDownloadMenuOpen(false);
  }

  function handleDownloadJson() {
    if (!result) return;
    const blob = new Blob([JSON.stringify(result.content, null, 2)], {
      type: "application/json;charset=utf-8",
    });
    triggerDownload(blob, `${slugify(result.title)}.json`);
    setDownloadMenuOpen(false);
  }

  const renderSvgDiagram = () => {
    if (!layout) return null;
    return (
      <svg
        ref={svgRef}
        xmlns="http://www.w3.org/2000/svg"
        width={layout.width}
        height={layout.height}
        viewBox={`0 0 ${layout.width} ${layout.height}`}
        style={{
          transform: `scale(${zoom})`,
          transformOrigin: "top left",
        }}
        className="transition-transform duration-150"
      >
        <defs>
          <pattern
            id="mindmap-grid"
            width="24"
            height="24"
            patternUnits="userSpaceOnUse"
          >
            <circle cx="2" cy="2" r="1" fill="#CBD5E1" fillOpacity="0.45" />
          </pattern>
        </defs>
        <rect width={layout.width} height={layout.height} fill="#FAFAFA" />
        <rect
          width={layout.width}
          height={layout.height}
          fill="url(#mindmap-grid)"
        />
        {renderEdges(layout.rootNode)}
        {renderNodes(layout.rootNode)}
      </svg>
    );
  };

  return (
    <div className="space-y-8 p-6">
      <div>
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-purple-100 p-3 text-purple-700">
            <Brain size={28} />
          </div>
          <div>
            <h1 className="text-3xl font-bold">Cartes mentales</h1>
            <p className="mt-1 text-gray-500">
              Transformez vos cours en cartes mentales visuelles et
              téléchargeables.
            </p>
          </div>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Formulaire à gauche */}
        <Card className="lg:col-span-4">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FileText size={20} />
              Votre contenu
            </CardTitle>
          </CardHeader>

          <CardContent className="space-y-5">
            <div>
              <label className="mb-2 block font-medium">
                Importer un fichier
              </label>

              <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-gray-300 p-6 text-center transition hover:border-purple-500 hover:bg-purple-50/30">
                <Upload size={28} className="mb-2 text-purple-600" />
                <span className="text-sm font-medium">
                  Cliquez pour choisir un fichier
                </span>
                <span className="mt-1 text-xs text-gray-500">
                  PDF, DOCX, PPTX, TXT
                </span>

                <input
                  type="file"
                  accept=".pdf,.docx,.pptx,.txt"
                  className="hidden"
                  onChange={(e) => {
                    setFile(e.target.files?.[0] || null);
                    setMessage("");
                  }}
                />
              </label>

              {file && (
                <div className="mt-3 flex items-center justify-between rounded-lg bg-purple-50 p-3">
                  <span className="truncate text-sm">{file.name}</span>
                  <button
                    onClick={() => setFile(null)}
                    className="ml-2 text-red-500"
                    aria-label="Supprimer le fichier"
                  >
                    <X size={18} />
                  </button>
                </div>
              )}
            </div>

            <div className="text-center text-xs font-semibold tracking-wider text-gray-400">
              OU
            </div>

            <div>
              <label className="mb-2 block font-medium">
                Saisir votre texte
              </label>
              <textarea
                value={text}
                onChange={(e) => {
                  setText(e.target.value);
                  setMessage("");
                }}
                placeholder="Collez ici votre cours ou votre texte..."
                rows={6}
                className="w-full rounded-xl border border-gray-300 p-3 text-sm outline-none focus:border-purple-500"
              />
            </div>

            <div>
              <label className="mb-2 block font-medium">
                Nombre de niveaux
              </label>
              <select
                value={levels}
                onChange={(e) => setLevels(e.target.value)}
                className="w-full rounded-lg border border-gray-300 p-2.5 text-sm"
              >
                <option value="2">2 niveaux</option>
                <option value="3">3 niveaux</option>
                <option value="4">4 niveaux</option>
                <option value="5">5 niveaux</option>
              </select>
            </div>

            <Button
              onClick={handleGenerate}
              disabled={loading}
              className="w-full bg-purple-600 hover:bg-purple-700"
            >
              <Sparkles size={18} className="mr-2" />
              {loading ? "Génération en cours..." : "Générer ma carte mentale"}
            </Button>

            {message && (
              <p className="rounded-lg bg-purple-50 p-3 text-sm text-purple-700">
                {message}
              </p>
            )}
          </CardContent>
        </Card>

        {/* Aperçu graphique + Téléchargement à droite */}
        <Card className="flex flex-col lg:col-span-8">
          <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-3 border-b pb-4">
            <CardTitle className="flex items-center gap-2">
              <Network size={20} className="text-purple-600" />
              {result ? result.title : "Aperçu de la carte mentale"}
            </CardTitle>

            {result && (
              <div className="flex flex-wrap items-center gap-2">
                {/* Contrôles de zoom */}
                <div className="flex items-center rounded-lg border bg-gray-50 p-1">
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-7 w-7"
                    onClick={() => setZoom((z) => Math.max(0.5, +(z - 0.15).toFixed(2)))}
                    title="Zoom arrière"
                  >
                    <ZoomOut size={15} />
                  </Button>
                  <span className="px-2 text-xs font-medium text-gray-600">
                    {Math.round(zoom * 100)}%
                  </span>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-7 w-7"
                    onClick={() => setZoom((z) => Math.min(2, +(z + 0.15).toFixed(2)))}
                    title="Zoom avant"
                  >
                    <ZoomIn size={15} />
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-7 w-7"
                    onClick={() => setZoom(1)}
                    title="Réinitialiser le zoom"
                  >
                    <RotateCcw size={14} />
                  </Button>
                </div>

                {/* Plein écran */}
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setIsFullscreen(true)}
                  title="Afficher en plein écran"
                >
                  <Maximize2 size={15} className="mr-1.5" />
                  Plein écran
                </Button>

                {/* Menu de téléchargement multi-formats */}
                <div className="relative">
                  <Button
                    size="sm"
                    className="bg-purple-600 hover:bg-purple-700"
                    onClick={() => setDownloadMenuOpen((open) => !open)}
                  >
                    <Download size={15} className="mr-1.5" />
                    Télécharger
                    <ChevronDown size={14} className="ml-1.5" />
                  </Button>

                  {downloadMenuOpen && (
                    <div className="absolute right-0 z-20 mt-2 w-56 rounded-xl border bg-white p-1.5 shadow-lg">
                      <button
                        onClick={handleDownloadPng}
                        className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-sm hover:bg-purple-50 hover:text-purple-700"
                      >
                        <ImageIcon size={16} className="text-purple-600" />
                        <div>
                          <div className="font-medium">Image PNG (.png)</div>
                          <div className="text-xs text-gray-500">
                            Haute résolution pour rapport
                          </div>
                        </div>
                      </button>

                      <button
                        onClick={handleDownloadSvg}
                        className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-sm hover:bg-purple-50 hover:text-purple-700"
                      >
                        <FileCode size={16} className="text-blue-600" />
                        <div>
                          <div className="font-medium">Vectoriel SVG (.svg)</div>
                          <div className="text-xs text-gray-500">
                            Zoom infini sans perte
                          </div>
                        </div>
                      </button>

                      <button
                        onClick={handleDownloadMarkdown}
                        className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-sm hover:bg-purple-50 hover:text-purple-700"
                      >
                        <FileText size={16} className="text-emerald-600" />
                        <div>
                          <div className="font-medium">Markdown (.md)</div>
                          <div className="text-xs text-gray-500">
                            Plan hiérarchique texte
                          </div>
                        </div>
                      </button>

                      <button
                        onClick={handleDownloadJson}
                        className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-sm hover:bg-purple-50 hover:text-purple-700"
                      >
                        <FileJson size={16} className="text-amber-600" />
                        <div>
                          <div className="font-medium">Données JSON (.json)</div>
                          <div className="text-xs text-gray-500">
                            Structure brute complète
                          </div>
                        </div>
                      </button>
                    </div>
                  )}
                </div>
              </div>
            )}
          </CardHeader>

          <CardContent className="flex-1 p-0">
            {result && layout ? (
              <div className="h-[540px] w-full overflow-auto rounded-b-xl bg-slate-50">
                <div
                  style={{
                    width: layout.width * zoom,
                    height: layout.height * zoom,
                  }}
                >
                  {renderSvgDiagram()}
                </div>
              </div>
            ) : (
              <div className="flex min-h-[540px] flex-col items-center justify-center p-6 text-center">
                <div className="rounded-full bg-purple-100 p-6 text-purple-600">
                  <Brain size={48} />
                </div>
                <h3 className="mt-5 text-xl font-semibold">
                  Votre carte mentale apparaîtra ici
                </h3>
                <p className="mt-2 max-w-sm text-sm text-gray-500">
                  Importez un document ou saisissez un texte, puis téléchargez
                  le schéma en PNG, SVG, Markdown ou JSON.
                </p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Modale Plein écran */}
      {isFullscreen && result && layout && (
        <div className="fixed inset-0 z-50 flex flex-col bg-white">
          <div className="flex items-center justify-between border-b px-6 py-4">
            <h2 className="text-lg font-bold">{result.title}</h2>
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setZoom((z) => Math.max(0.5, +(z - 0.15).toFixed(2)))}
              >
                <ZoomOut size={16} />
              </Button>
              <span className="px-2 text-sm font-medium">
                {Math.round(zoom * 100)}%
              </span>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setZoom((z) => Math.min(2, +(z + 0.15).toFixed(2)))}
              >
                <ZoomIn size={16} />
              </Button>
              <Button size="sm" variant="outline" onClick={handleDownloadPng}>
                <Download size={16} className="mr-1.5" />
                PNG
              </Button>
              <Button
                size="sm"
                variant="secondary"
                onClick={() => setIsFullscreen(false)}
              >
                <Minimize2 size={16} className="mr-1.5" />
                Fermer
              </Button>
            </div>
          </div>

          <div className="flex-1 overflow-auto bg-slate-50 p-6">
            <div
              style={{
                width: layout.width * zoom,
                height: layout.height * zoom,
              }}
            >
              {renderSvgDiagram()}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}