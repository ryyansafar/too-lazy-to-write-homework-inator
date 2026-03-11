"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  PenLine, FileDown, Loader2, Sparkles, Wand2, Plus, Trash2,
  Upload, Scissors, Download, BrainCircuit, FileText
} from "lucide-react";

export default function Home() {
  const [activeTab, setActiveTab] = useState<"generate" | "train">("generate");
  const [genMethod, setGenMethod] = useState<"text" | "pdf">("text");

  // Generation State
  const [questions, setQuestions] = useState([""]);
  const [genFile, setGenFile] = useState<File | null>(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const [pdfPath, setPdfPath] = useState<string | null>(null);
  const [genError, setGenError] = useState<string | null>(null);

  // Training State
  const [trainFiles, setTrainFiles] = useState<File[]>([]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [isTraining, setIsTraining] = useState(false);
  const [processedZipPath, setProcessedZipPath] = useState<string | null>(null);
  const [jobId, setJobId] = useState<string | null>(null);
  const [trainError, setTrainError] = useState<string | null>(null);
  const [trainStatus, setTrainStatus] = useState<string | null>(null);

  // Generation Handlers
  const addQuestion = () => setQuestions([...questions, ""]);
  const removeQuestion = (idx: number) => setQuestions(questions.filter((_, i) => i !== idx));
  const updateQuestion = (idx: number, val: string) => {
    const newQ = [...questions];
    newQ[idx] = val;
    setQuestions(newQ);
  };

  const handleGenerate = async () => {
    setIsGenerating(true);
    setPdfPath(null);
    setGenError(null);
    try {
      let res;
      if (genMethod === "text") {
        const validQ = questions.filter(q => q.trim() !== "");
        if (validQ.length === 0) return;
        res = await fetch("http://localhost:8000/generate_assignment", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ questions: validQ }),
        });
      } else {
        if (!genFile) return;
        const formData = new FormData();
        formData.append("file", genFile);
        res = await fetch("http://localhost:8000/generate_from_pdf", {
          method: "POST",
          body: formData,
        });
      }

      if (!res.ok) throw new Error("Generation failed");
      const data = await res.json();
      setPdfPath(data.pdf_path);
    } catch (err) {
      setGenError("Something went wrong with generation.");
    } finally {
      setIsGenerating(false);
    }
  };

  // Training Handlers
  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      setTrainFiles([...trainFiles, ...Array.from(e.target.files)]);
    }
  };

  const removeTrainFile = (idx: number) => {
    setTrainFiles(trainFiles.filter((_, i) => i !== idx));
  };

  const handleTrainUpload = async () => {
    if (trainFiles.length === 0) return;
    setIsProcessing(true);
    setProcessedZipPath(null);
    setJobId(null);
    setTrainError(null);
    setTrainStatus(null);

    const formData = new FormData();
    trainFiles.forEach(file => formData.append("files", file));

    try {
      const res = await fetch("http://localhost:8000/train/upload_and_process", {
        method: "POST",
        body: formData,
      });
      if (!res.ok) throw new Error("Processing failed");
      const data = await res.json();
      setProcessedZipPath(data.zip_path);

      // Extract jobId from zip_path (e.g. outputs/training/processed_JOBID.zip)
      const idMatch = data.zip_path.match(/processed_(.+)\.zip/);
      if (idMatch) setJobId(idMatch[1]);

    } catch (err) {
      setTrainError("Failed to process handwriting PDFs.");
    } finally {
      setIsProcessing(false);
    }
  };

  const handleTrainModel = async () => {
    if (!jobId) return;
    setIsTraining(true);
    setTrainError(null);
    setTrainStatus("Initializing LoRA training... This may take a few minutes.");

    try {
      const res = await fetch(`http://localhost:8000/train/train_style?job_id=${jobId}`, {
        method: "POST",
      });
      if (!res.ok) throw new Error("Training failed to start");
      const data = await res.json();
      setTrainStatus("Training in progress. The model will be ready shortly!");
    } catch (err) {
      setTrainError("Failed to start AI training.");
      setTrainStatus(null);
    } finally {
      setIsTraining(false);
    }
  };

  const handleDownloadSource = () => {
    if (!processedZipPath) return;
    window.open(`http://localhost:8000/train/download_sources?path=${encodeURIComponent(processedZipPath)}`, "_blank");
  };

  return (
    <main className="min-h-screen flex flex-col items-center justify-center p-6 text-white relative overflow-hidden">
      <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] bg-purple-600/20 blur-[120px] rounded-full" />
      <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] bg-blue-600/20 blur-[120px] rounded-full" />

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-2xl z-10 py-12"
      >
        <div className="text-center mb-8">
          <div className="flex items-center justify-center gap-3 mb-4">
            <div className="p-3 bg-purple-600 rounded-2xl shadow-lg shadow-purple-500/20">
              <PenLine size={32} />
            </div>
            <h1 className="text-4xl md:text-5xl font-bold tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-white to-gray-400">
              too-lazy-to-write-inator
            </h1>
          </div>

          {/* Tabs */}
          <div className="flex justify-center gap-4 mt-8">
            <button
              onClick={() => setActiveTab("generate")}
              className={`px-6 py-2 rounded-full font-medium transition-all ${activeTab === "generate" ? "bg-white/20 text-white" : "text-gray-500 hover:text-white"}`}
            >
              Generate Assignment
            </button>
            <button
              onClick={() => setActiveTab("train")}
              className={`px-6 py-2 rounded-full font-medium transition-all ${activeTab === "train" ? "bg-white/20 text-white" : "text-gray-500 hover:text-white"}`}
            >
              Train My Handwriting
            </button>
          </div>
        </div>

        <div className="glass-morphism p-8 rounded-3xl animate-glow">
          <AnimatePresence mode="wait">
            {activeTab === "generate" ? (
              <motion.div
                key="generate"
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: 20 }}
                className="space-y-6"
              >
                {/* Method Selector */}
                <div className="flex bg-black/40 p-1 rounded-xl">
                  <button
                    onClick={() => setGenMethod("text")}
                    className={`flex-1 py-2 text-sm rounded-lg transition-all ${genMethod === "text" ? "bg-white/10 text-white" : "text-gray-500"}`}
                  >
                    Type Questions
                  </button>
                  <button
                    onClick={() => setGenMethod("pdf")}
                    className={`flex-1 py-2 text-sm rounded-lg transition-all ${genMethod === "pdf" ? "bg-white/10 text-white" : "text-gray-500"}`}
                  >
                    Upload Textual PDF
                  </button>
                </div>

                {genMethod === "text" ? (
                  <div className="space-y-4">
                    <label className="text-sm font-medium text-gray-300 mb-2 block flex items-center gap-2">
                      <Sparkles size={16} className="text-purple-400" />
                      Assignment Questions
                    </label>
                    {questions.map((q, idx) => (
                      <div key={idx} className="flex gap-2">
                        <textarea
                          value={q}
                          onChange={(e) => updateQuestion(idx, e.target.value)}
                          placeholder={`Question ${idx + 1}`}
                          className="flex-1 bg-black/40 border border-white/10 rounded-xl p-3 text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-purple-500/50 transition-all resize-none h-20"
                        />
                        {questions.length > 1 && (
                          <button onClick={() => removeQuestion(idx)} className="p-2 text-gray-500 hover:text-red-400">
                            <Trash2 size={18} />
                          </button>
                        )}
                      </div>
                    ))}
                    <button onClick={addQuestion} className="flex items-center gap-2 text-sm text-purple-400 hover:text-purple-300 font-medium">
                      <Plus size={16} /> Add Another Question
                    </button>
                  </div>
                ) : (
                  <div className="space-y-4">
                    <label className="text-sm font-medium text-gray-300 mb-2 block flex items-center gap-2">
                      <FileText size={16} className="text-purple-400" />
                      Textual PDF Answer File
                    </label>
                    <div className="border-2 border-dashed border-white/10 rounded-2xl p-8 text-center hover:border-purple-500/50 transition-all cursor-pointer relative">
                      <input
                        type="file"
                        accept=".pdf"
                        onChange={(e) => setGenFile(e.target.files?.[0] || null)}
                        className="absolute inset-0 opacity-0 cursor-pointer"
                      />
                      <Upload size={32} className="mx-auto mb-4 text-gray-400" />
                      <p className="text-gray-400">{genFile ? genFile.name : "Drag & drop or browse"}</p>
                    </div>
                  </div>
                )}

                <div className="pt-4 space-y-4">
                  <button
                    onClick={handleGenerate}
                    disabled={isGenerating || (genMethod === "text" && questions.every(q => !q.trim())) || (genMethod === "pdf" && !genFile)}
                    className="w-full py-4 bg-gradient-to-r from-purple-600 to-blue-600 rounded-2xl font-semibold text-lg flex items-center justify-center gap-2"
                  >
                    {isGenerating ? <><Loader2 className="animate-spin" /> Forging...</> : <><Wand2 size={20} /> Generate</>}
                  </button>
                  {pdfPath && (
                    <button onClick={() => window.open(`http://localhost:8000/download_pdf?path=${encodeURIComponent(pdfPath)}`, "_blank")}
                      className="w-full py-4 bg-white/10 border border-white/20 rounded-2xl font-semibold text-lg flex items-center justify-center gap-2"
                    >
                      <FileDown size={20} /> Download Handwritten PDF
                    </button>
                  )}
                </div>
                {genError && <p className="text-red-400 text-center text-sm">{genError}</p>}
              </motion.div>
            ) : (
              <motion.div
                key="train"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                className="space-y-6"
              >
                <div className="space-y-4">
                  <label className="text-sm font-medium text-gray-300 mb-2 block flex items-center gap-2">
                    <BrainCircuit size={16} className="text-blue-400" />
                    Upload Handwriting Samples (PDFs)
                  </label>
                  <div className="border-2 border-dashed border-white/10 rounded-2xl p-8 text-center hover:border-purple-500/50 transition-all cursor-pointer relative">
                    <input
                      type="file"
                      multiple
                      accept=".pdf"
                      onChange={handleFileChange}
                      className="absolute inset-0 opacity-0 cursor-pointer"
                    />
                    <Upload size={32} className="mx-auto mb-4 text-gray-400" />
                    <p className="text-gray-400">Drag & drop or <span className="text-purple-400">browse</span></p>
                    <p className="text-xs text-gray-600 mt-2">Support for multiple scanned PDFs</p>
                  </div>

                  {trainFiles.length > 0 && (
                    <div className="space-y-2 max-h-40 overflow-y-auto pr-2">
                      {trainFiles.map((f, i) => (
                        <div key={i} className="flex justify-between items-center bg-white/5 p-3 rounded-xl">
                          <span className="text-sm truncate max-w-[80%] text-gray-300">{f.name}</span>
                          <button onClick={() => removeTrainFile(i)} className="text-gray-500 hover:text-red-400">
                            <Trash2 size={16} />
                          </button>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <div className="pt-4 space-y-4">
                  <button
                    onClick={handleTrainUpload}
                    disabled={isProcessing || isTraining || trainFiles.length === 0}
                    className="w-full py-4 bg-gradient-to-r from-blue-600 to-cyan-600 rounded-2xl font-semibold text-lg flex items-center justify-center gap-2"
                  >
                    {isProcessing ? <><Loader2 className="animate-spin" /> Processing samples...</> : <><Scissors size={20} /> Process Training Data</>}
                  </button>

                  {jobId && (
                    <button
                      onClick={handleTrainModel}
                      disabled={isTraining || isProcessing}
                      className="w-full py-4 bg-gradient-to-r from-purple-600 to-pink-600 rounded-2xl font-semibold text-lg flex items-center justify-center gap-2"
                    >
                      {isTraining ? <><Loader2 className="animate-spin" /> Training AI...</> : <><BrainCircuit size={20} /> Train My Handwriting AI</>}
                    </button>
                  )}

                  {processedZipPath && (
                    <button onClick={handleDownloadSource}
                      className="w-full py-4 bg-white/10 border border-white/20 rounded-2xl font-semibold text-lg flex items-center justify-center gap-2"
                    >
                      <Download size={20} /> Download Source Files
                    </button>
                  )}
                </div>
                {trainStatus && <p className="text-blue-400 text-center text-sm italic">{trainStatus}</p>}
                {trainError && <p className="text-red-400 text-center text-sm">{trainError}</p>}
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </motion.div>

      <footer className="absolute bottom-6 text-gray-600 text-xs text-center w-full">
        Powered by too-lazy-to-write-inator AI • Built for the lazy geniuses
      </footer>
    </main>
  );
}
