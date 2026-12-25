import React, { useRef, useState } from "react";

type ThemeMode = "light" | "dark";
type ProcessStatus = "idle" | "processing" | "ready" | "error";

export default function App() {
  const [theme, setTheme] = useState<ThemeMode>("dark");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [backgroundFile, setBackgroundFile] = useState<File | null>(null);
  const [backgroundPreviewUrl, setBackgroundPreviewUrl] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [status, setStatus] = useState<ProcessStatus>("idle");
  const [errorMessage, setErrorMessage] = useState<string>("");
  const [outputPdfUrl, setOutputPdfUrl] = useState<string | null>(null);
  const [outputFileName, setOutputFileName] = useState<string>("");
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const bgInputRef = useRef<HTMLInputElement | null>(null);
  type LabelError = {
    sheet?: string;
    row?: number | null;
    product?: string;
    message: string;
  };

  const [labelErrors, setLabelErrors] = useState<LabelError[]>([]);

  const isDark = theme === "dark";

  const acceptedExtensions = [".xls", ".xlsx", ".pdf"];
  const acceptedBgExtensions = [".png", ".jpg", ".jpeg"];

  const clearOutput = () => {
    if (outputPdfUrl) URL.revokeObjectURL(outputPdfUrl);
      setOutputPdfUrl(null);
      setOutputFileName("");
      setLabelErrors([]);
  };

  const isValidFile = (file: File): boolean => {
    const lowerName = file.name.toLowerCase();
    return acceptedExtensions.some((ext) => lowerName.endsWith(ext));
  };

  const isValidBgFile = (file: File): boolean => {
    const lowerName = file.name.toLowerCase();
    return acceptedBgExtensions.some((ext) => lowerName.endsWith(ext));
  };

  const handleFileSelect = (file: File | undefined) => {
    if (!file) return;
    if (!isValidFile(file)) {
      setStatus("error");
      setErrorMessage("Unsupported file format. Please upload .xls, .xlsx, or .pdf.");
      return;
    }

    if (outputPdfUrl) {
      URL.revokeObjectURL(outputPdfUrl);
      setOutputPdfUrl(null);
    }

    setSelectedFile(file);
    setStatus("idle");
    setErrorMessage("");
  };

  const handleBackgroundSelect = (file: File | undefined) => {
    if (!file) return;
    if (!isValidBgFile(file)) {
      setStatus("error");
      setErrorMessage("Unsupported template format. Please upload .png, .jpg, or .jpeg.");
      return;
    }

    if (backgroundPreviewUrl) {
      URL.revokeObjectURL(backgroundPreviewUrl);
    }

    setBackgroundFile(file);
    setBackgroundPreviewUrl(URL.createObjectURL(file));
    setStatus("idle");
    setErrorMessage("");
  };

  const handleClearBackground = () => {
    if (backgroundPreviewUrl) {
      URL.revokeObjectURL(backgroundPreviewUrl);
    }
    setBackgroundFile(null);
    setBackgroundPreviewUrl(null);
    if (bgInputRef.current) {
      bgInputRef.current.value = "";
    }
  };

  const handleDrop = (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setIsDragging(false);
    const file = event.dataTransfer.files?.[0];
    handleFileSelect(file);
  };

  const handleGeneratePdf = async () => {
    if (!selectedFile) return;

    setStatus("processing");
    setErrorMessage("");

    try {
      const formData = new FormData();
      formData.append("file", selectedFile);
      if (backgroundFile) {
        formData.append("background", backgroundFile);
      }

      const response = await fetch("http://localhost:8000/api/generate-labels", {
        method: "POST",
        body: formData,
      });

 if (!response.ok) {
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    const data = await response.json();
    setLabelErrors(
      data.errors ?? [{ message: data.error ?? "Failed to generate output PDF." }]
    );
    setStatus("error");
    return;
  }
  const detail = await response.text();
  throw new Error(detail || "Failed to generate output PDF.");
}
      const pdfBlob = await response.blob();
      const blobUrl = URL.createObjectURL(pdfBlob);
      const baseName = selectedFile.name.replace(/\.[^/.]+$/, "");

      setOutputPdfUrl(blobUrl);
      setOutputFileName(`${baseName}_labels.pdf`);
      setStatus("ready");
    } catch (err) {
      setStatus("error");
      setErrorMessage(
        err instanceof Error ? err.message : "Unexpected error while generating PDF."
      );
    }
  };

  const handleReset = () => {
    if (outputPdfUrl) {
      URL.revokeObjectURL(outputPdfUrl);
    }
    setSelectedFile(null);
    setOutputPdfUrl(null);
    setOutputFileName("");
    setStatus("idle");
    setErrorMessage("");
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  const formatBytes = (bytes: number): string => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  return (
    <div
      className={`min-h-screen transition-colors duration-200 ${
        isDark ? "bg-neutral-950 text-neutral-100" : "bg-neutral-50 text-neutral-900"
      }`}
    >
      <div className="mx-auto flex min-h-screen max-w-3xl flex-col justify-between px-6 py-10">
        <header className="flex items-center justify-between">
          <div>
            <p
              className={`text-xs font-medium uppercase tracking-widest ${
                isDark ? "text-neutral-400" : "text-neutral-500"
              }`}
            >
              Print Price Automation
            </p>
            <h1 className="mt-1 text-2xl font-semibold tracking-tight">
              Label PDF Generator
            </h1>
          </div>

          <button
            type="button"
            onClick={() => setTheme(isDark ? "light" : "dark")}
            aria-label="Toggle color theme"
            className={`inline-flex items-center gap-2 rounded-full border px-4 py-2 text-xs font-medium transition ${
              isDark
                ? "border-neutral-800 bg-neutral-900 text-neutral-200 hover:bg-neutral-800"
                : "border-neutral-200 bg-white text-neutral-700 hover:bg-neutral-100"
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                isDark ? "bg-amber-400" : "bg-neutral-900"
              }`}
            />
            {isDark ? "Light mode" : "Dark mode"}
          </button>
        </header>

        <main className="my-10 space-y-6">
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setIsDragging(true);
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            className={`cursor-pointer rounded-2xl border border-dashed p-10 text-center transition ${
              isDragging
                ? isDark
                  ? "border-white bg-neutral-900"
                  : "border-neutral-900 bg-neutral-100"
                : isDark
                ? "border-neutral-800 bg-neutral-900/50 hover:border-neutral-700 hover:bg-neutral-900"
                : "border-neutral-300 bg-white hover:border-neutral-400 hover:bg-neutral-50"
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".xls,.xlsx,.pdf"
              onChange={(e) => handleFileSelect(e.target.files?.[0])}
              className="hidden"
            />

            <div
              className={`mx-auto flex h-12 w-12 items-center justify-center rounded-xl border ${
                isDark
                  ? "border-neutral-800 bg-neutral-950 text-neutral-300"
                  : "border-neutral-200 bg-neutral-50 text-neutral-700"
              }`}
            >
              <svg
                xmlns="http://www.w3.org/2000/svg"
                className="h-5 w-5"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={1.75}
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="M12 16V4m0 0l-4 4m4-4l4 4M4 20h16"
                />
              </svg>
            </div>

            <p className="mt-4 text-sm font-medium">
              Drop your spreadsheet or PDF here, or{" "}
              <span className="underline underline-offset-4">browse</span>
            </p>
            <p className="mt-1 text-xs text-neutral-500">
              Supports .xls, .xlsx, and .pdf files
            </p>
          </div>

          <div
            className={`flex flex-wrap items-center justify-between gap-4 rounded-2xl border px-5 py-4 ${
              isDark
                ? "border-neutral-800 bg-neutral-900/60"
                : "border-neutral-200 bg-white"
            }`}
          >
            <div className="flex min-w-0 items-center gap-3">
              {backgroundPreviewUrl ? (
                <img
                  src={backgroundPreviewUrl}
                  alt="Label background preview"
                  className="h-12 w-9 rounded-md border border-neutral-700/40 object-cover"
                />
              ) : (
                <div
                  className={`flex h-12 w-9 items-center justify-center rounded-md border text-[10px] font-medium ${
                    isDark
                      ? "border-neutral-800 bg-neutral-950 text-neutral-500"
                      : "border-neutral-200 bg-neutral-50 text-neutral-400"
                  }`}
                >
                  A4
                </div>
              )}
              <div className="min-w-0">
                <p className="text-sm font-medium">
                  Label background (optional)
                </p>
                <p
                  className={`truncate text-xs ${
                    isDark ? "text-neutral-400" : "text-neutral-500"
                  }`}
                >
                  {backgroundFile
                    ? `${backgroundFile.name} (${formatBytes(backgroundFile.size)})`
                    : "Upload a PNG or JPG exported from CorelDRAW"}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <input
                ref={bgInputRef}
                type="file"
                accept=".png,.jpg,.jpeg"
                onChange={(e) => handleBackgroundSelect(e.target.files?.[0])}
                className="hidden"
              />
              {backgroundFile && (
                <button
                  type="button"
                  onClick={handleClearBackground}
                  className={`rounded-xl px-3 py-2 text-xs font-medium transition ${
                    isDark
                      ? "text-neutral-400 hover:bg-neutral-800 hover:text-neutral-200"
                      : "text-neutral-500 hover:bg-neutral-100 hover:text-neutral-900"
                  }`}
                >
                  Remove
                </button>
              )}
              <button
                type="button"
                onClick={() => bgInputRef.current?.click()}
                className={`rounded-xl border px-3.5 py-2 text-xs font-medium transition ${
                  isDark
                    ? "border-neutral-700 text-neutral-200 hover:bg-neutral-800"
                    : "border-neutral-300 text-neutral-700 hover:bg-neutral-100"
                }`}
              >
                {backgroundFile ? "Change image" : "Choose PNG/JPG"}
              </button>
            </div>
          </div>

          {selectedFile && (
            <div
              className={`flex items-center justify-between rounded-2xl border px-5 py-4 ${
                isDark
                  ? "border-neutral-800 bg-neutral-900/60"
                  : "border-neutral-200 bg-white"
              }`}
            >
              <div className="min-w-0">
                <p className="truncate text-sm font-medium">{selectedFile.name}</p>
                <p
                  className={`text-xs ${
                    isDark ? "text-neutral-400" : "text-neutral-500"
                  }`}
                >
                  {formatBytes(selectedFile.size)}
                </p>
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={handleReset}
                  className={`rounded-xl px-3 py-2 text-xs font-medium transition ${
                    isDark
                      ? "text-neutral-400 hover:bg-neutral-800 hover:text-neutral-200"
                      : "text-neutral-500 hover:bg-neutral-100 hover:text-neutral-900"
                  }`}
                >
                  Clear
                </button>
                <button
                  type="button"
                  disabled={status === "processing"}
                  onClick={handleGeneratePdf}
                  className={`rounded-xl px-4 py-2 text-xs font-medium transition disabled:opacity-50 ${
                    isDark
                      ? "bg-white text-neutral-950 hover:bg-neutral-200"
                      : "bg-neutral-900 text-white hover:bg-neutral-800"
                  }`}
                >
                  {status === "processing" ? "Generating..." : "Generate PDF"}
                </button>
              </div>
            </div>
          )}

          {status === "error" && labelErrors.length > 0 && (
  <div
    className={`max-h-72 overflow-y-auto rounded-2xl border px-5 py-4 text-xs ${
      isDark
        ? "border-red-900/60 bg-red-950/40 text-red-300"
        : "border-red-200 bg-red-50 text-red-700"
    }`}
  >
    <p className="font-medium">
      {labelErrors.length} problem(s) found. Fix the spreadsheet and generate again.
    </p>
    <ul className="mt-2 space-y-1">
      {labelErrors.map((e, i) => (
        <li key={i}>
          {e.sheet && <span className="font-medium">{e.sheet}</span>}
          {e.row != null && ` · row ${e.row}`}
          {e.product && ` · ${e.product}`}
          {` — ${e.message}`}
        </li>
      ))}
    </ul>
  </div>
)}

          {status === "ready" && outputPdfUrl && (
            <div
              className={`space-y-4 rounded-2xl border p-5 ${
                isDark
                  ? "border-neutral-800 bg-neutral-900/60"
                  : "border-neutral-200 bg-white"
              }`}
            >
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-sm font-medium">Output ready</p>
                  <p
                    className={`text-xs ${
                      isDark ? "text-neutral-400" : "text-neutral-500"
                    }`}
                  >
                    {outputFileName}
                  </p>
                </div>

                <div className="flex items-center gap-2">
                  <a
                    href={outputPdfUrl}
                    target="_blank"
                    rel="noreferrer"
                    className={`rounded-xl border px-3.5 py-2 text-xs font-medium transition ${
                      isDark
                        ? "border-neutral-700 text-neutral-200 hover:bg-neutral-800"
                        : "border-neutral-300 text-neutral-700 hover:bg-neutral-100"
                    }`}
                  >
                    Open in tab
                  </a>
                  <a
                    href={outputPdfUrl}
                    download={outputFileName}
                    className={`rounded-xl px-3.5 py-2 text-xs font-medium transition ${
                      isDark
                        ? "bg-white text-neutral-950 hover:bg-neutral-200"
                        : "bg-neutral-900 text-white hover:bg-neutral-800"
                    }`}
                  >
                    Download PDF
                  </a>
                </div>
              </div>

              <div
                className={`overflow-hidden rounded-xl border ${
                  isDark ? "border-neutral-800" : "border-neutral-200"
                }`}
              >
                <iframe
                  src={outputPdfUrl}
                  title="Generated Labels PDF"
                  className="h-96 w-full"
                />
              </div>
            </div>
          )}
        </main>

        <footer
          className={`text-xs ${
            isDark ? "text-neutral-600" : "text-neutral-400"
          }`}
        >
          Upload a price sheet (.xls/.xlsx) or PDF, plus an optional label background image.
        </footer>
      </div>
    </div>
  );
}
