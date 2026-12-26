import React, { useRef, useState } from "react";

type ThemeMode = "light" | "dark";
type ProcessStatus = "idle" | "processing" | "ready" | "error";

type LabelError = {
  sheet?: string;
  row?: number | null;
  product?: string;
  message: string;
};

type ImageSize = { width: number; height: number };

const API_URL = `http://${window.location.hostname}:8000`;
const GENERATE_URL = `${API_URL}/api/generate-labels`;

const ACCEPTED_EXTENSIONS = [".xls", ".xlsx"];
const ACCEPTED_BG_EXTENSIONS = [".png", ".jpg", ".jpeg"];

const A4_RATIO = 1.4142;
const A4_TOLERANCE = 0.03;
const MIN_BG_WIDTH = 1240;

const hasExtension = (file: File, extensions: string[]): boolean => {
  const lowerName = file.name.toLowerCase();
  return extensions.some((ext) => lowerName.endsWith(ext));
};

const formatBytes = (bytes: number): string => {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
};

const readImageSize = (url: string): Promise<ImageSize> =>
  new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () =>
      resolve({ width: img.naturalWidth, height: img.naturalHeight });
    img.onerror = () => reject(new Error("Could not read the image."));
    img.src = url;
  });

const toLabelErrors = (data: unknown): LabelError[] => {
  const body = data as { errors?: LabelError[]; error?: string } | null;
  if (body && Array.isArray(body.errors) && body.errors.length > 0) {
    return body.errors;
  }
  return [{ message: body?.error ?? "Failed to generate output PDF." }];
};

export default function App() {
  const [theme, setTheme] = useState<ThemeMode>("dark");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [backgroundFile, setBackgroundFile] = useState<File | null>(null);
  const [backgroundPreviewUrl, setBackgroundPreviewUrl] = useState<
    string | null
  >(null);
  const [backgroundSize, setBackgroundSize] = useState<ImageSize | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [status, setStatus] = useState<ProcessStatus>("idle");
  const [errorMessage, setErrorMessage] = useState<string>("");
  const [labelErrors, setLabelErrors] = useState<LabelError[]>([]);
  const [outputPdfUrl, setOutputPdfUrl] = useState<string | null>(null);
  const [outputFileName, setOutputFileName] = useState<string>("");
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const bgInputRef = useRef<HTMLInputElement | null>(null);

  const isDark = theme === "dark";

  const card = isDark
    ? "border-neutral-800 bg-neutral-900/60"
    : "border-neutral-200 bg-white";
  const muted = isDark ? "text-neutral-400" : "text-neutral-500";
  const errorBox = isDark
    ? "border-red-900/60 bg-red-950/40 text-red-300"
    : "border-red-200 bg-red-50 text-red-700";
  const warningText = isDark ? "text-amber-400" : "text-amber-700";
  const ghostButton = `rounded-xl px-3 py-2 text-xs font-medium transition ${
    isDark
      ? "text-neutral-400 hover:bg-neutral-800 hover:text-neutral-200"
      : "text-neutral-500 hover:bg-neutral-100 hover:text-neutral-900"
  }`;
  const outlineButton = `rounded-xl border px-3.5 py-2 text-xs font-medium transition ${
    isDark
      ? "border-neutral-700 text-neutral-200 hover:bg-neutral-800"
      : "border-neutral-300 text-neutral-700 hover:bg-neutral-100"
  }`;
  const primaryButton = `rounded-xl px-4 py-2 text-xs font-medium transition disabled:opacity-50 ${
    isDark
      ? "bg-white text-neutral-950 hover:bg-neutral-200"
      : "bg-neutral-900 text-white hover:bg-neutral-800"
  }`;

  const clearOutput = () => {
    if (outputPdfUrl) URL.revokeObjectURL(outputPdfUrl);
    setOutputPdfUrl(null);
    setOutputFileName("");
    setLabelErrors([]);
    setErrorMessage("");
  };

  const resetFeedback = () => {
    clearOutput();
    setStatus("idle");
  };

  const fail = (message: string) => {
    setStatus("error");
    setErrorMessage(message);
  };

  const handleFileSelect = (file: File | undefined) => {
    if (!file) return;
    resetFeedback();
    if (!hasExtension(file, ACCEPTED_EXTENSIONS)) {
      fail("Unsupported file format. Please upload .xls or .xlsx.");
      return;
    }
    setSelectedFile(file);
  };

  const handleBackgroundSelect = async (file: File | undefined) => {
    if (!file) return;
    resetFeedback();
    if (!hasExtension(file, ACCEPTED_BG_EXTENSIONS)) {
      fail(
        "Unsupported background format. Please upload .png, .jpg, or .jpeg.",
      );
      return;
    }

    const url = URL.createObjectURL(file);
    try {
      const size = await readImageSize(url);
      if (Math.abs(size.height / size.width - A4_RATIO) > A4_TOLERANCE) {
        URL.revokeObjectURL(url);
        fail(
          `The background is ${size.width}×${size.height} px, which is not A4 portrait. Export it again with a 1:1.414 ratio (for example 1240×1754 px).`,
        );
        return;
      }
      if (backgroundPreviewUrl) URL.revokeObjectURL(backgroundPreviewUrl);
      setBackgroundFile(file);
      setBackgroundPreviewUrl(url);
      setBackgroundSize(size);
    } catch {
      URL.revokeObjectURL(url);
      fail("Could not read the background image. Try exporting it again.");
    }
  };

  const handleClearBackground = () => {
    resetFeedback();
    if (backgroundPreviewUrl) URL.revokeObjectURL(backgroundPreviewUrl);
    setBackgroundFile(null);
    setBackgroundPreviewUrl(null);
    setBackgroundSize(null);
    if (bgInputRef.current) bgInputRef.current.value = "";
  };

  const handleDrop = (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setIsDragging(false);
    handleFileSelect(event.dataTransfer.files?.[0]);
  };

  const handleGeneratePdf = async () => {
    if (!selectedFile) return;

    clearOutput();
    setStatus("processing");

    try {
      const formData = new FormData();
      formData.append("file", selectedFile);
      if (backgroundFile) {
        formData.append("background", backgroundFile);
      }

      const response = await fetch(GENERATE_URL, {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const contentType = response.headers.get("content-type") || "";
        if (contentType.includes("application/json")) {
          const data = await response.json().catch(() => null);
          setLabelErrors(toLabelErrors(data));
          setStatus("error");
          return;
        }
        throw new Error(
          `The server returned an error (${response.status}). Check the API logs.`,
        );
      }

      const pdfBlob = await response.blob();
      const baseName = selectedFile.name.replace(/\.[^/.]+$/, "");

      setOutputPdfUrl(URL.createObjectURL(pdfBlob));
      setOutputFileName(`${baseName}_labels.pdf`);
      setStatus("ready");
    } catch (err) {
      fail(
        err instanceof TypeError
          ? "Could not reach the API or read the file. Check that the server is running and, if you edited the spreadsheet, select it again."
          : err instanceof Error
            ? err.message
            : "Unexpected error while generating the PDF.",
      );
    }
  };

  const handleReset = () => {
    resetFeedback();
    setSelectedFile(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const showErrors =
    status === "error" && (labelErrors.length > 0 || errorMessage !== "");

  return (
    <div
      className={`min-h-screen transition-colors duration-200 ${
        isDark
          ? "bg-neutral-950 text-neutral-100"
          : "bg-neutral-50 text-neutral-900"
      }`}
    >
      <div className="mx-auto flex min-h-screen max-w-3xl flex-col justify-between px-6 py-10">
        <header className="flex items-center justify-between">
          <div>
            <p
              className={`text-xs font-medium uppercase tracking-widest ${muted}`}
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
            role="button"
            tabIndex={0}
            onDragOver={(e) => {
              e.preventDefault();
              setIsDragging(true);
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                fileInputRef.current?.click();
              }
            }}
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
              accept=".xls,.xlsx"
              onChange={(e) => {
                handleFileSelect(e.target.files?.[0]);
                e.target.value = "";
              }}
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
              Drop your spreadsheet here, or{" "}
              <span className="underline underline-offset-4">browse</span>
            </p>
            <p className="mt-1 text-xs text-neutral-500">
              Supports .xls and .xlsx files
            </p>
          </div>

          <div
            className={`flex flex-wrap items-center justify-between gap-4 rounded-2xl border px-5 py-4 ${card}`}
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
                <p className={`truncate text-xs ${muted}`}>
                  {backgroundFile
                    ? `${backgroundFile.name} (${formatBytes(backgroundFile.size)}${
                        backgroundSize
                          ? ` · ${backgroundSize.width}×${backgroundSize.height} px`
                          : ""
                      })`
                    : "A4 portrait PNG or JPG, at least 1240×1754 px"}
                </p>
                {backgroundSize && backgroundSize.width < MIN_BG_WIDTH && (
                  <p className={`text-xs ${warningText}`}>
                    Low resolution: the printed label may look blurry.
                  </p>
                )}
              </div>
            </div>

            <div className="flex items-center gap-2">
              <input
                ref={bgInputRef}
                type="file"
                accept=".png,.jpg,.jpeg"
                onChange={(e) => {
                  void handleBackgroundSelect(e.target.files?.[0]);
                  e.target.value = "";
                }}
                className="hidden"
              />
              {backgroundFile && (
                <button
                  type="button"
                  onClick={handleClearBackground}
                  className={ghostButton}
                >
                  Remove
                </button>
              )}
              <button
                type="button"
                onClick={() => bgInputRef.current?.click()}
                className={outlineButton}
              >
                {backgroundFile ? "Change image" : "Choose PNG/JPG"}
              </button>
            </div>
          </div>

          {selectedFile && (
            <div
              className={`flex items-center justify-between rounded-2xl border px-5 py-4 ${card}`}
            >
              <div className="min-w-0">
                <p className="truncate text-sm font-medium">
                  {selectedFile.name}
                </p>
                <p className={`text-xs ${muted}`}>
                  {formatBytes(selectedFile.size)}
                </p>
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={status === "processing"}
                  onClick={handleReset}
                  className={`${ghostButton} disabled:opacity-50`}
                >
                  Clear
                </button>
                <button
                  type="button"
                  disabled={status === "processing"}
                  onClick={handleGeneratePdf}
                  className={primaryButton}
                >
                  {status === "processing" ? "Generating..." : "Generate PDF"}
                </button>
              </div>
            </div>
          )}

          {showErrors && (
            <div
              role="alert"
              className={`max-h-72 overflow-y-auto rounded-2xl border px-5 py-4 text-xs ${errorBox}`}
            >
              {labelErrors.length > 0 ? (
                <>
                  <p className="font-medium">
                    {labelErrors.length}{" "}
                    {labelErrors.length === 1 ? "problem" : "problems"} found.
                    Fix {labelErrors.length === 1 ? "it" : "them"} and generate
                    again.
                  </p>
                  <ul className="mt-2 space-y-1">
                    {labelErrors.map((e, i) => (
                      <li key={i}>
                        {e.sheet && (
                          <span className="font-medium">{e.sheet}</span>
                        )}
                        {e.row != null && ` · row ${e.row}`}
                        {e.product && ` · ${e.product}`}
                        {` — ${e.message}`}
                      </li>
                    ))}
                  </ul>
                </>
              ) : (
                <p>{errorMessage}</p>
              )}
            </div>
          )}

          {status === "ready" && outputPdfUrl && (
            <div className={`space-y-4 rounded-2xl border p-5 ${card}`}>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-sm font-medium">Output ready</p>
                  <p className={`text-xs ${muted}`}>{outputFileName}</p>
                </div>

                <div className="flex items-center gap-2">
                  <a
                    href={outputPdfUrl}
                    target="_blank"
                    rel="noreferrer"
                    className={outlineButton}
                  >
                    Open in tab
                  </a>
                  <a
                    href={outputPdfUrl}
                    download={outputFileName}
                    className={primaryButton}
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
          className={`text-xs ${isDark ? "text-neutral-600" : "text-neutral-400"}`}
        >
          Upload a price sheet (.xls/.xlsx) and an optional A4 label background
          image.
        </footer>
      </div>
    </div>
  );
}
