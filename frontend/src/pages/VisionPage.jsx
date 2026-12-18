import React, { useState } from 'react';
import { Eye, Film, Loader2, Play, Sparkles, Upload } from 'lucide-react';
import { api } from '../services/api';
import { usePlatform } from '../hooks/usePlatform';
import {
  AdvancedSection,
  EmptyHint,
  ErrorBanner,
  ModuleCard,
  PageIntro,
  PlainSummaryBox,
} from '../components/SimpleUi';

export default function VisionPage() {
  const { visionResult, setVisionResult } = usePlatform();

  const [mode, setMode] = useState('image');
  const [imageFile, setImageFile] = useState(null);
  const [imagePreviewUrl, setImagePreviewUrl] = useState('');
  const [imageTask, setImageTask] = useState('full');
  const [operation, setOperation] = useState('enhance_clahe');
  const [confThreshold, setConfThreshold] = useState(0.25);

  const [videoFile, setVideoFile] = useState(null);
  const [maxFrames, setMaxFrames] = useState(4);
  const [videoDetect, setVideoDetect] = useState(true);
  const [videoResult, setVideoResult] = useState(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleRunImage = async (e) => {
    e.preventDefault();
    if (!imageFile) return;
    setError('');
    setLoading(true);
    try {
      const fd = new FormData();
      fd.append('file', imageFile);
      fd.append('task', imageTask);
      fd.append('operation', operation);
      fd.append('confidence_threshold', String(confThreshold));
      fd.append('top_k', '5');
      const res = await api.runVisionImage(fd);
      setVisionResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleRunVideo = async (e) => {
    e.preventDefault();
    if (!videoFile) return;
    setError('');
    setLoading(true);
    try {
      const fd = new FormData();
      fd.append('file', videoFile);
      fd.append('max_frames', String(maxFrames));
      fd.append('run_object_detection', String(videoDetect));
      fd.append('confidence_threshold', String(confThreshold));
      const res = await api.runVisionVideo(fd);
      setVideoResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const topClass = visionResult?.classification?.predictions?.[0];
  const detectionCount = visionResult?.object_detection?.detection_count ?? 0;

  return (
    <div className="space-y-6">
      <PageIntro
        moduleId="vision"
        icon={Eye}
        badge="Computer Vision Lab"
        title="Understand Images & Videos (Computer Vision)"
        description="Inspect pictures and short video clips using MobileNetV3 classification, OpenCV enhancement, YOLOv8 object detection, and DeepLabV3 segmentation."
        example="Upload a product photo or street scene to classify what appears, enhance clarity, highlight regions, and draw boxes around objects."
        helpText="Supported formats: PNG, JPG, WEBP, BMP for images; MP4, AVI, MOV, WEBM for short video clips."
        guide={{
          what: 'Multi-model visual intelligence combining OpenCV, MobileNetV3, YOLOv8, and DeepLabV3.',
          why: 'Automates visual inspection, object counting, and scene understanding.',
          input: 'Upload any picture (.png, .jpg, .webp) or short video clip (.mp4, .avi, .mov).',
          process: 'Preprocesses image, classifies scene, draws bounding boxes, and segments regions.',
          result: 'Side-by-side visual comparisons, object list with confidence %, and region coverage.',
        }}
      />

      {/* Mode Switcher */}
      <div className="inline-flex rounded-xl border border-orange-200 bg-white p-1 shadow-sm">
        <button
          type="button"
          onClick={() => setMode('image')}
          className={`inline-flex items-center gap-1.5 px-4 py-2 text-xs font-semibold rounded-lg transition-colors ${
            mode === 'image' ? 'bg-[#EA580C] text-white' : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          <Eye className="w-3.5 h-3.5" />
          Analyze an Image
        </button>
        <button
          type="button"
          onClick={() => setMode('video')}
          className={`inline-flex items-center gap-1.5 px-4 py-2 text-xs font-semibold rounded-lg transition-colors ${
            mode === 'video' ? 'bg-[#EA580C] text-white' : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          <Film className="w-3.5 h-3.5" />
          Analyze a Video Clip
        </button>
      </div>

      {mode === 'image' ? (
        <form onSubmit={handleRunImage}>
          <ModuleCard
            moduleId="vision"
            icon={Eye}
            title="Step 1: Upload an Image & Choose Vision Checks"
            subtitle="Run classification, object detection, semantic segmentation, and OpenCV enhancement."
          >
            <div className="p-5 space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5 items-end">
                <div>
                  <label className="block text-xs font-medium text-slate-800 mb-1">
                    Choose Image (.png, .jpg, .webp)
                  </label>
                  <label className="inline-flex items-center justify-center w-full gap-1.5 px-3 py-2 rounded-lg border border-slate-200 bg-white hover:bg-orange-50/60 text-xs font-medium text-slate-800 cursor-pointer truncate">
                    <Upload className="w-3.5 h-3.5 text-[#EA580C] shrink-0" />
                    <span className="truncate">
                      {imageFile ? imageFile.name : 'Choose a picture from your computer'}
                    </span>
                    <input
                      type="file"
                      accept=".png,.jpg,.jpeg,.bmp,.webp"
                      onChange={(e) => {
                        const f = e.target.files?.[0] || null;
                        setImageFile(f);
                        if (f) setImagePreviewUrl(URL.createObjectURL(f));
                      }}
                      className="hidden"
                    />
                  </label>
                </div>

                <div>
                  <label className="block text-xs font-medium text-slate-800 mb-1">
                    Vision Workflow
                  </label>
                  <select
                    value={imageTask}
                    onChange={(e) => setImageTask(e.target.value)}
                    className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-xs text-slate-900"
                  >
                    <option value="full">Run All Image Checks (Classify, Detect, Segment &amp; Enhance)</option>
                    <option value="classify">Image Classification (MobileNetV3)</option>
                    <option value="detect">Object Detection (YOLOv8 Bounding Boxes)</option>
                    <option value="segment">Image Segmentation (DeepLabV3 Regions)</option>
                    <option value="process">Image Processing (OpenCV Enhancement)</option>
                    <option value="features">Extract CNN Visual Embedding</option>
                  </select>
                </div>
              </div>

              {imagePreviewUrl && (
                <div className="p-3 rounded-xl bg-orange-50/50 border border-orange-200 flex items-center gap-4">
                  <img
                    src={imagePreviewUrl}
                    alt="Selected preview"
                    className="h-20 w-20 object-cover rounded-lg border border-orange-200 bg-white"
                  />
                  <div className="text-xs text-slate-700 space-y-0.5">
                    <div className="font-semibold text-slate-900">Ready to analyze: {imageFile?.name}</div>
                    <div>Click &ldquo;Analyze Image&rdquo; below to run the selected Computer Vision models.</div>
                  </div>
                </div>
              )}

              <AdvancedSection title="Advanced Image Options (OpenCV filter style & YOLO confidence threshold)">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                  <div>
                    <label className="block font-medium text-slate-800 mb-1">
                      OpenCV Image Processing Operation
                    </label>
                    <select
                      value={operation}
                      onChange={(e) => setOperation(e.target.value)}
                      className="w-full bg-white border border-slate-200 rounded-lg px-3 py-1.5 text-slate-900"
                    >
                      <option value="enhance_clahe">Auto-Enhance Contrast (CLAHE)</option>
                      <option value="sharpen">Sharpen Details</option>
                      <option value="canny_edges">Outline Edges (Canny)</option>
                      <option value="gaussian_blur">Soften / Gaussian Blur</option>
                      <option value="grayscale">Black &amp; White (Grayscale)</option>
                      <option value="normalize">Balance Brightness</option>
                      <option value="rotate_90">Rotate 90°</option>
                      <option value="flip_horizontal">Flip Horizontally</option>
                    </select>
                  </div>

                  <div>
                    <label className="block font-medium text-slate-800 mb-1">
                      Object Detection Threshold ({Math.round(confThreshold * 100)}%)
                    </label>
                    <input
                      type="range"
                      min="0.1"
                      max="0.8"
                      step="0.05"
                      value={confThreshold}
                      onChange={(e) => setConfThreshold(Number(e.target.value))}
                      className="w-full mt-2 accent-[#EA580C]"
                    />
                  </div>
                </div>
              </AdvancedSection>

              <ErrorBanner message={error} />

              <button
                type="submit"
                disabled={!imageFile || loading}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#EA580C] hover:bg-orange-700 text-xs font-semibold text-white shadow-sm disabled:opacity-50"
              >
                {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
                {loading ? 'Processing Image...' : 'Analyze Image'}
              </button>
            </div>
          </ModuleCard>
        </form>
      ) : (
        <form onSubmit={handleRunVideo}>
          <ModuleCard
            moduleId="vision"
            icon={Film}
            title="Step 1: Upload a Short Video Clip"
            subtitle="Samples evenly spaced frames and runs YOLOv8 object detection across snapshots."
          >
            <div className="p-5 space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5 items-end">
                <div>
                  <label className="block text-xs font-medium text-slate-800 mb-1">
                    Video File (Max 25 MB)
                  </label>
                  <label className="inline-flex items-center justify-center w-full gap-1.5 px-3 py-2 rounded-lg border border-slate-200 bg-white hover:bg-orange-50/60 text-xs font-medium text-slate-800 cursor-pointer truncate">
                    <Upload className="w-3.5 h-3.5 text-[#EA580C] shrink-0" />
                    <span className="truncate">{videoFile ? videoFile.name : 'Choose MP4 / AVI / MOV'}</span>
                    <input
                      type="file"
                      accept=".mp4,.avi,.mov,.webm,.mkv"
                      onChange={(e) => setVideoFile(e.target.files?.[0] || null)}
                      className="hidden"
                    />
                  </label>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-800 mb-1">
                    Frames to Sample (1–12)
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={12}
                    value={maxFrames}
                    onChange={(e) => setMaxFrames(e.target.value)}
                    className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-xs text-slate-900"
                  />
                </div>
                <label className="inline-flex items-center gap-2 text-xs text-slate-800 pb-2">
                  <input
                    type="checkbox"
                    checked={videoDetect}
                    onChange={(e) => setVideoDetect(e.target.checked)}
                  />
                  Detect &amp; box objects in each frame
                </label>
              </div>

              <ErrorBanner message={error} />

              <button
                type="submit"
                disabled={!videoFile || loading}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#EA580C] hover:bg-orange-700 text-xs font-semibold text-white shadow-sm disabled:opacity-50"
              >
                {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
                {loading ? 'Analyzing Video Frames...' : 'Analyze Video'}
              </button>
            </div>
          </ModuleCard>
        </form>
      )}

      {mode === 'image' && !visionResult && (
        <EmptyHint
          title="No picture analyzed yet"
          description="Pick an image file above and click Analyze Image to see classifications, object detections, segmentation overlays, and visual comparisons."
        />
      )}

      {mode === 'image' && visionResult && (
        <div className="space-y-5">
          <PlainSummaryBox moduleId="vision" title="What AI Saw in Your Picture">
            <p>
              {topClass
                ? `Best match: "${topClass.label}" (${Math.round(topClass.confidence * 100)}% certainty). `
                : 'Picture analyzed. '}
              {visionResult.object_detection
                ? `Detected ${detectionCount} recognizable object(s) inside the frame.`
                : ''}
            </p>
          </PlainSummaryBox>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {imagePreviewUrl && (
              <div className="bg-white border border-slate-200 rounded-xl shadow-sm p-3.5 space-y-2">
                <div className="text-xs font-semibold text-slate-900">Original Picture</div>
                <img src={imagePreviewUrl} alt="Original" className="max-h-56 mx-auto rounded-lg" />
              </div>
            )}
            {visionResult.processing?.processed_image_base64_png && (
              <div className="bg-white border border-slate-200 rounded-xl shadow-sm p-3.5 space-y-2">
                <div className="text-xs font-semibold text-slate-900">Image Processing</div>
                <img
                  src={`data:image/png;base64,${visionResult.processing.processed_image_base64_png}`}
                  alt="Processed"
                  className="max-h-56 mx-auto rounded-lg"
                />
              </div>
            )}
            {visionResult.object_detection?.annotated_image_base64_png && (
              <div className="bg-white border border-slate-200 rounded-xl shadow-sm p-3.5 space-y-2">
                <div className="text-xs font-semibold text-slate-900">
                  Object Detection ({detectionCount})
                </div>
                <img
                  src={`data:image/png;base64,${visionResult.object_detection.annotated_image_base64_png}`}
                  alt="Detections"
                  className="max-h-56 mx-auto rounded-lg"
                />
              </div>
            )}
            {visionResult.segmentation?.segmentation_overlay_base64_png && (
              <div className="bg-white border border-slate-200 rounded-xl shadow-sm p-3.5 space-y-2">
                <div className="text-xs font-semibold text-slate-900">Image Segmentation</div>
                <img
                  src={`data:image/png;base64,${visionResult.segmentation.segmentation_overlay_base64_png}`}
                  alt="Segmentation"
                  className="max-h-56 mx-auto rounded-lg"
                />
              </div>
            )}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {visionResult.classification && (
              <ModuleCard moduleId="vision" icon={Eye} title="Image Classification (Top Labels)">
                <div className="p-5 space-y-2.5 text-xs">
                  {(visionResult.classification.predictions || []).map((p) => (
                    <div key={p.rank} className="space-y-0.5">
                      <div className="flex justify-between">
                        <span className="font-medium text-slate-900">{p.label}</span>
                        <span className="font-mono text-slate-500">
                          {Math.round(p.confidence * 100)}%
                        </span>
                      </div>
                      <div className="h-1.5 bg-slate-100 rounded-full overflow-hidden">
                        <div
                          className="h-full bg-[#EA580C] rounded-full"
                          style={{ width: `${Math.round(p.confidence * 100)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </ModuleCard>
            )}

            {visionResult.object_detection && (
              <ModuleCard moduleId="vision" icon={Sparkles} title="Object Detection Results">
                <div className="p-5 text-xs space-y-2">
                  {visionResult.object_detection.status === 'pretrained_model_required' ? (
                    <p className="text-amber-700">
                      Object detection weights were unavailable right now, so no bounding boxes were fabricated.
                    </p>
                  ) : visionResult.object_detection.detections.length > 0 ? (
                    <table className="min-w-full text-left">
                      <thead className="border-b border-slate-200 text-slate-500">
                        <tr>
                          <th className="py-1.5">Detected Object</th>
                          <th className="py-1.5">Confidence</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {visionResult.object_detection.detections.map((d, i) => (
                          <tr key={i}>
                            <td className="py-1.5 font-semibold text-slate-900">{d.label}</td>
                            <td className="py-1.5 font-mono text-slate-700">
                              {Math.round(d.confidence * 100)}%
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  ) : (
                    <p className="text-slate-500">
                      No objects met the current certainty threshold. Try lowering it in Advanced Options.
                    </p>
                  )}
                </div>
              </ModuleCard>
            )}
          </div>

          {visionResult.segmentation && (
            <ModuleCard moduleId="vision" icon={Eye} title="Image Segmentation Regions">
              <div className="p-5 space-y-2.5 text-xs">
                <p className="text-slate-600">{visionResult.segmentation.summary}</p>
                <div className="flex flex-wrap gap-2">
                  {visionResult.segmentation.regions.slice(0, 6).map((r) => (
                    <span
                      key={r.class_id}
                      className="px-2.5 py-1 rounded-full bg-orange-50 border border-orange-200 text-[#C2410C] font-medium"
                    >
                      {r.label}: {r.coverage_percentage}%
                    </span>
                  ))}
                </div>
              </div>
            </ModuleCard>
          )}

          <AdvancedSection title="Technical Details (Models executed, coordinates & visual embedding)">
            <div className="space-y-2 text-xs text-slate-600">
              {visionResult.classification && (
                <div>
                  Classifier: <span className="font-mono">{visionResult.classification.model}</span>
                </div>
              )}
              {visionResult.object_detection && (
                <div>
                  Detector: <span className="font-mono">{visionResult.object_detection.model}</span>
                  {visionResult.object_detection.detections.length > 0 && (
                    <pre className="mt-1 bg-[#F4F6FA] border border-slate-200 rounded-lg p-2.5 overflow-x-auto">
                      {JSON.stringify(visionResult.object_detection.detections, null, 2)}
                    </pre>
                  )}
                </div>
              )}
              {visionResult.features && (
                <div className="font-mono bg-[#F4F6FA] border border-slate-200 rounded-lg p-2.5">
                  {visionResult.features.model} embedding dim={visionResult.features.embedding_dim}, norm={visionResult.features.l2_norm}
                </div>
              )}
            </div>
          </AdvancedSection>
        </div>
      )}

      {mode === 'video' && videoResult && (
        <div className="space-y-4">
          <PlainSummaryBox moduleId="vision" title="Video Analysis Summary">
            <p>{videoResult.summary}</p>
            <p className="text-slate-600">
              Sampled {videoResult.video_metadata.sampled_frames} frame(s) ({videoResult.video_metadata.duration_seconds ?? 'N/A'}s clip).
            </p>
          </PlainSummaryBox>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {videoResult.frames.map((fr) => (
              <div key={fr.frame_index} className="bg-white border border-slate-200 rounded-xl shadow-sm p-3.5 space-y-2">
                <div className="flex justify-between text-xs text-slate-500">
                  <span className="font-medium text-slate-800">Frame #{fr.frame_index}</span>
                  <span>{fr.timestamp_sec !== null ? `${fr.timestamp_sec}s` : ''}</span>
                </div>
                <img
                  src={`data:image/png;base64,${fr.frame_base64_png}`}
                  alt={`Snapshot ${fr.frame_index}`}
                  className="w-full h-40 object-contain rounded-lg bg-[#F4F6FA]"
                />
                <div className="text-[11px] font-medium text-slate-600">
                  Objects spotted: {fr.detection_count}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
