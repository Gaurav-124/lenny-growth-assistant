import React from "react";
import ReactMarkdown from "react-markdown";

/**
 * Renders generated artifacts.
 *
 * Markdown: rendered via react-markdown, which does not interpret raw HTML
 * by default — this is the "safe path" the brief asks us to prefer.
 *
 * HTML: rendered inside a sandboxed <iframe> WITHOUT `allow-scripts`, so any
 * <script> tag that slipped past server-side sanitization still cannot
 * execute. This is the primary isolation boundary; app/agents/artifact_agent.py
 * also strips scripts/handlers server-side as defense in depth.
 */
export default function ArtifactViewer({ artifact }) {
  if (!artifact) {
    return (
      <div className="artifact-viewer artifact-viewer--empty">
        <p>No artifact yet. Ask the assistant to turn this conversation into a doc.</p>
      </div>
    );
  }

  return (
    <div className="artifact-viewer">
      <div className="artifact-viewer__header">
        <h3>{artifact.title}</h3>
        <span className="artifact-viewer__badge">{artifact.type}</span>
      </div>

      {artifact.type === "markdown" ? (
        <div className="artifact-viewer__markdown">
          <ReactMarkdown>{artifact.content}</ReactMarkdown>
        </div>
      ) : (
        <iframe
          title={`Artifact: ${artifact.title}`}
          className="artifact-viewer__iframe"
          sandbox="allow-same-origin"
          srcDoc={artifact.content}
        />
      )}

      <p className="artifact-viewer__note">
        HTML artifacts render in a sandboxed frame with scripts disabled — only markup and CSS run.
      </p>
    </div>
  );
}
