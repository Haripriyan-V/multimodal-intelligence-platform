import React, { useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Eye,
  Film,
  Info,
  Leaf,
  Loader2,
  Play,
  ShieldAlert,
  SlidersHorizontal,
  Sparkles,
  Sprout,
  Upload,
} from 'lucide-react';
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

const OP_LABELS = {
  enhance_clahe: 'Auto-Enhance Contrast (CLAHE)',
  denoise: 'Reduce Noise (Denoise)',
  contrast_stretch: 'Stretch Contrast',
  color_correction: 'Color Correction (White Balance)',
  sharpen: 'Sharpen Details (Unsharp Mask)',
  canny_edges: 'Outline Edges (Canny)',
  gaussian_blur: 'Gaussian Blur',
  grayscale: 'Grayscale',
  normalize: 'Normalize Brightness',
  rotate_90: 'Rotate 90°',
  flip_horizontal: 'Flip Horizontally',
  original: 'Original',
};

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

  const pd = visionResult?.plant_disease;
  const topGeneralClass = visionResult?.classification?.predictions?.[0];
  const detectionCount = visionResult?.object_detection?.detection_count ?? 0;
  const originalBase64 = visionResult?.processing?.original_image_base64_png;
  const processedBase64 = visionResult?.processing?.processed_image_base64_png;
  const originalImageSrc = originalBase64
    ? `data:image/png;base64,${originalBase64}`
    : imagePreviewUrl;

  const showGeneralClassificationCard =
    visionResult?.classification &&
    (visionResult.task === 'classify' || (!pd || !pd.is_plant_leaf));

  return (
    <div className="space-y-6">
      <PageIntro
        moduleId="vision"
        icon={Eye}
        badge="Computer Vision & Plant Diagnostics"
        title="Understand Images & Videos (Computer Vision)"
        description="Run dedicated plant leaf validation and 38-class PlantVillage disease diagnosis alongside OpenCV image enhancement, YOLOv8 object detection, DeepLabV3 segmentation, and bounded video analysis."
        example="Upload a potato or tomato leaf photo to identify crop species, disease symptoms, model confidence, and agricultural prevention steps."
        helpText="Supported formats: PNG, JPG, WEBP, BMP for images; MP4, AVI, MOV, WEBM, MKV for short video clips."
        guide={{
          what: 'Domain-separated Computer Vision pipeline with dedicated PlantVillage leaf disease diagnosis, OpenCV processing, YOLOv8, and DeepLabV3.',
          why: 'Prevents generic ImageNet labels from misdiagnosing plant leaves while supporting general object detection and segmentation independently.',
          input: 'Upload any leaf or scene photo (.png, .jpg, .webp, .bmp) or short video clip (.mp4, .avi, .mov).',
          process: 'Validates leaf presence, runs calibrated PlantVillage disease inference, applies OpenCV enhancement, and runs independent detection/segmentation.',
          result: 'Clear visual comparison, verified crop/disease card, symptoms, recommendations, and isolated detection/segmentation outputs.',
        }}
      />

      {/* Mode Switcher */}
      <div className="inline-flex rounded-xl border border-orange-200 bg-white p-1 shadow-sm">
        <button
          type="button"
          onClick={() => setMode('image')}
          className={`inline-flex items-center gap-2 px-4 py-2 text-[13.5px] font-medium rounded-lg transition-colors ${
            mode === 'image' ? 'bg-[#EA580C] text-white' : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          <Eye className="w-4 h-4" />
          Analyze an Image
        </button>
        <button
          type="button"
          onClick={() => setMode('video')}
          className={`inline-flex items-center gap-2 px-4 py-2 text-[13.5px] font-medium rounded-lg transition-colors ${
            mode === 'video' ? 'bg-[#EA580C] text-white' : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          <Film className="w-4 h-4" />
          Analyze a Video Clip
        </button>
      </div>

      {mode === 'image' ? (
        <form onSubmit={handleRunImage}>
          <ModuleCard
            moduleId="vision"
            icon={Eye}
            title="Step 1: Upload an Image & Choose Vision Workflow"
            subtitle="Each vision task runs independently—a failure in one model never blocks another."
          >
            <div className="p-5 space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 items-end">
                <div>
                  <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                    Choose Image (.png, .jpg, .webp, .bmp)
                  </label>
                  <label className="inline-flex items-center justify-center w-full gap-2 px-3.5 py-2.5 rounded-lg border border-slate-200 bg-white hover:bg-orange-50/60 text-[13.5px] font-medium text-slate-800 cursor-pointer truncate">
                    <Upload className="w-4 h-4 text-[#EA580C] shrink-0" />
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
                  <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                    Vision Workflow
                  </label>
                  <select
                    value={imageTask}
                    onChange={(e) => setImageTask(e.target.value)}
                    className="w-full bg-white border border-slate-200 rounded-lg px-3.5 py-2.5 text-[14px] text-slate-900"
                  >
                    <option value="full">
                      Complete Analysis (Plant Disease, Process, Detect &amp; Segment)
                    </option>
                    <option value="plant_disease">
                      Plant Leaf Disease Detection (38-Class PlantVillage)
                    </option>
                    <option value="process">Image Processing &amp; Enhancement (OpenCV)</option>
                    <option value="detect">Object Detection (YOLOv8 Bounding Boxes)</option>
                    <option value="segment">Image Segmentation (DeepLabV3 Regions)</option>
                    <option value="classify">General Image Classification (ImageNet-1K)</option>
                    <option value="features">Extract CNN Visual Embedding</option>
                  </select>
                </div>
              </div>

              {imagePreviewUrl && (
                <div className="p-3.5 rounded-xl bg-orange-50/50 border border-orange-200 flex items-center gap-4">
                  <img
                    src={imagePreviewUrl}
                    alt="Selected preview"
                    className="h-20 w-20 object-cover rounded-lg border border-orange-200 bg-white shrink-0"
                  />
                  <div className="space-y-1 min-w-0">
                    <div className="text-[14px] font-semibold text-slate-900 truncate">
                      Ready to analyze: {imageFile?.name}
                    </div>
                    <div className="text-[13px] text-slate-600">
                      Click &ldquo;Analyze Image&rdquo; below to execute the selected Computer Vision pipeline.
                    </div>
                  </div>
                </div>
              )}

              <AdvancedSection title="Image Processing Filter & Detection Confidence Options">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                      OpenCV Image Processing Operation
                    </label>
                    <select
                      value={operation}
                      onChange={(e) => setOperation(e.target.value)}
                      className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900"
                    >
                      <option value="enhance_clahe">Auto-Enhance Contrast (CLAHE)</option>
                      <option value="denoise">Reduce Noise (Non-Local Means)</option>
                      <option value="contrast_stretch">Stretch Contrast (Percentile)</option>
                      <option value="color_correction">Auto Color Correction (White Balance)</option>
                      <option value="sharpen">Sharpen Details (Unsharp Mask)</option>
                      <option value="canny_edges">Outline Edges (Canny)</option>
                      <option value="gaussian_blur">Soften / Gaussian Blur</option>
                      <option value="grayscale">Black &amp; White (Grayscale)</option>
                      <option value="normalize">Balance Brightness (Normalize)</option>
                      <option value="rotate_90">Rotate 90°</option>
                      <option value="flip_horizontal">Flip Horizontally</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                      YOLO Detection Confidence Threshold ({Math.round(confThreshold * 100)}%)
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
                className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-[#EA580C] hover:bg-orange-700 text-[13.5px] font-semibold text-white shadow-sm disabled:opacity-50"
              >
                {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
                {loading ? 'Analyzing Image...' : 'Analyze Image'}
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
            subtitle="Samples evenly spaced frames with bounded resolution and runs YOLOv8 object detection."
          >
            <div className="p-5 space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
                <div>
                  <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                    Video File (Max 25 MB)
                  </label>
                  <label className="inline-flex items-center justify-center w-full gap-2 px-3.5 py-2.5 rounded-lg border border-slate-200 bg-white hover:bg-orange-50/60 text-[13.5px] font-medium text-slate-800 cursor-pointer truncate">
                    <Upload className="w-4 h-4 text-[#EA580C] shrink-0" />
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
                  <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                    Frames to Sample (1–12)
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={12}
                    value={maxFrames}
                    onChange={(e) => setMaxFrames(e.target.value)}
                    className="w-full bg-white border border-slate-200 rounded-lg px-3.5 py-2 text-[14px] text-slate-900"
                  />
                </div>
                <label className="inline-flex items-center gap-2 text-[13.5px] font-medium text-slate-800 pb-2.5">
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
                className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-[#EA580C] hover:bg-orange-700 text-[13.5px] font-semibold text-white shadow-sm disabled:opacity-50"
              >
                {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
                {loading ? 'Analyzing Video Frames...' : 'Analyze Video'}
              </button>
            </div>
          </ModuleCard>
        </form>
      )}

      {mode === 'image' && !visionResult && (
        <EmptyHint
          title="No image analyzed yet"
          description="Upload a plant leaf or scene image above and click Analyze Image to inspect original vs. processed views, plant disease diagnosis, object detections, and segmentation overlays."
        />
      )}

      {mode === 'image' && visionResult && (
        <div className="space-y-6">
          {/* Executive Summary */}
          <PlainSummaryBox moduleId="vision" title="Computer Vision Analysis Summary">
            {pd ? (
              <p>
                {pd.status === 'completed' ? (
                  <>
                    <strong>Plant Disease Diagnosis:</strong> {pd.plant_species} — {pd.disease_name}{' '}
                    ({Math.round((pd.confidence || 0) * 100)}% model confidence).
                  </>
                ) : pd.status === 'no_leaf_detected' ? (
                  <>
                    <strong>Leaf Validation:</strong> {pd.message}
                  </>
                ) : (
                  <>
                    <strong>Plant Disease Check:</strong> {pd.message}
                  </>
                )}
              </p>
            ) : (
              <p>
                {topGeneralClass
                  ? `General ImageNet label: "${topGeneralClass.label}" (${Math.round(
                      topGeneralClass.confidence * 100
                    )}% confidence). `
                  : 'Image analysis completed. '}
              </p>
            )}
            {visionResult.object_detection && (
              <p className="text-[13px] text-slate-600">
                Generic COCO Object Detection: {visionResult.object_detection.message || `${detectionCount} object(s) detected.`}
              </p>
            )}
          </PlainSummaryBox>

          {/* 1 & 2: Original Image vs Processed Image Comparison */}
          {(originalImageSrc || processedBase64) && (
            <section className="space-y-3">
              <h2 className="text-[17px] sm:text-[18px] font-semibold text-slate-900">
                1. Visual Inspection &amp; Image Processing Comparison
              </h2>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {originalImageSrc && (
                  <div className="bg-white border border-slate-200 rounded-xl shadow-sm p-4 space-y-2.5">
                    <div className="flex items-center justify-between gap-2">
                      <h3 className="text-[15px] font-semibold text-slate-900">Original Image</h3>
                      {visionResult.processing?.metadata && (
                        <span className="text-[12px] text-slate-500">
                          {visionResult.processing.metadata.original_width}×
                          {visionResult.processing.metadata.original_height}px
                        </span>
                      )}
                    </div>
                    <img
                      src={originalImageSrc}
                      alt="Original uploaded image"
                      className="max-h-72 w-full object-contain rounded-lg bg-[#F4F6FA] border border-slate-100"
                    />
                  </div>
                )}

                {processedBase64 && (
                  <div className="bg-white border border-slate-200 rounded-xl shadow-sm p-4 space-y-2.5">
                    <div className="flex items-center justify-between gap-2">
                      <h3 className="text-[15px] font-semibold text-slate-900 flex items-center gap-1.5">
                        <SlidersHorizontal className="w-4 h-4 text-[#EA580C]" />
                        Processed Image
                      </h3>
                      <span className="text-[12px] font-medium px-2 py-0.5 rounded-full bg-slate-100 text-slate-700">
                        {OP_LABELS[visionResult.processing.operation] || visionResult.processing.operation}
                      </span>
                    </div>
                    <img
                      src={`data:image/png;base64,${processedBase64}`}
                      alt="Processed OpenCV output"
                      className="max-h-72 w-full object-contain rounded-lg bg-[#F4F6FA] border border-slate-100"
                    />
                    {visionResult.processing?.metadata && (
                      <div className="text-[12px] text-slate-500 flex flex-wrap gap-3">
                        <span>
                          Sharpness: {visionResult.processing.metadata.processed_sharpness_var ?? '—'}
                        </span>
                        <span>
                          Contrast std: {visionResult.processing.metadata.processed_contrast_std ?? '—'}
                        </span>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </section>
          )}

          {/* 3 & 4: Plant Disease Classification & Disease Confidence */}
          {pd && (
            <ModuleCard
              moduleId="vision"
              icon={Leaf}
              title="2. Plant Disease Classification & Confidence"
              subtitle="Dedicated 38-class PlantVillage classifier with calibrated leaf validation"
              action={
                pd.status === 'completed' ? (
                  <span
                    className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full border text-[12px] font-medium ${
                      pd.is_healthy
                        ? 'bg-green-50 text-green-800 border-green-200'
                        : 'bg-amber-50 text-amber-800 border-amber-200'
                    }`}
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    {pd.is_healthy ? 'Healthy Leaf' : 'Disease Detected'}
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full border text-[12px] font-medium bg-slate-100 text-slate-700 border-slate-200">
                    <ShieldAlert className="w-3.5 h-3.5" />
                    {pd.status === 'no_leaf_detected' ? 'No Leaf Detected' : 'Uncertain / Guarded'}
                  </span>
                )
              }
            >
              <div className="p-5 space-y-4">
                {pd.leaf_validation?.quality_warnings?.length > 0 && (
                  <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-[13px] text-amber-900 flex items-start gap-2">
                    <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-amber-700" />
                    <div>
                      <span className="font-medium">Image Quality Notice: </span>
                      {pd.leaf_validation.quality_warnings.join(' ')}
                    </div>
                  </div>
                )}

                {pd.status === 'no_leaf_detected' && (
                  <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-1.5">
                    <div className="text-[15px] font-semibold text-slate-900">
                      {pd.message}
                    </div>
                    {pd.leaf_validation?.rejection_reason && (
                      <p className="text-[13px] text-slate-600">
                        Reason: {pd.leaf_validation.rejection_reason}
                      </p>
                    )}
                    <p className="text-[12.5px] text-slate-500">
                      No plant disease diagnosis or treatment recommendations were generated because a supported plant leaf was not verified.
                    </p>
                  </div>
                )}

                {pd.status === 'uncertain' && (
                  <div className="space-y-3">
                    <div className="p-4 rounded-xl bg-amber-50/70 border border-amber-200 space-y-1.5">
                      <div className="text-[15px] font-semibold text-slate-900">
                        Uncertain Plant Disease Prediction
                      </div>
                      <p className="text-[14px] text-slate-700 leading-[1.55]">{pd.message}</p>
                      <p className="text-[12.5px] text-slate-600">
                        Treatment recommendations are withheld when confidence is below the calibrated threshold ({Math.round((pd.calibrated_threshold || 0.6) * 100)}%).
                      </p>
                    </div>
                    {pd.predictions?.length > 0 && (
                      <div className="space-y-2">
                        <div className="text-[13px] font-medium text-slate-700">
                          Low-Confidence Candidate Classes (Unverified)
                        </div>
                        {pd.predictions.slice(0, 3).map((p) => (
                          <div key={p.rank} className="flex justify-between text-[13px] text-slate-600">
                            <span>
                              {p.plant_species} — {p.disease_name}
                            </span>
                            <span className="font-mono">{(p.confidence * 100).toFixed(1)}%</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {(pd.status === 'pretrained_model_required' || pd.status === 'error') && (
                  <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-[13.5px] text-red-800">
                    {pd.message}
                  </div>
                )}

                {pd.status === 'completed' && (
                  <div className="space-y-4">
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                      <div className="p-4 rounded-xl bg-[#F4F6FA] border border-slate-200">
                        <div className="text-[12px] text-slate-500">Plant Species</div>
                        <div className="text-[18px] font-semibold text-slate-900 mt-1">
                          {pd.plant_species}
                        </div>
                      </div>
                      <div className="p-4 rounded-xl bg-[#F4F6FA] border border-slate-200">
                        <div className="text-[12px] text-slate-500">Predicted Condition</div>
                        <div className="text-[18px] font-semibold text-slate-900 mt-1">
                          {pd.disease_name}
                        </div>
                      </div>
                      <div className="p-4 rounded-xl bg-[#F4F6FA] border border-slate-200 space-y-1.5">
                        <div className="flex items-center justify-between text-[12px] text-slate-500">
                          <span>Disease Confidence</span>
                          <span className="capitalize font-medium text-slate-700">
                            {pd.confidence_band}
                          </span>
                        </div>
                        <div className="text-[18px] font-semibold text-slate-900 font-mono">
                          {(pd.confidence * 100).toFixed(1)}%
                        </div>
                        <div className="h-2 bg-slate-200 rounded-full overflow-hidden">
                          <div
                            className={`h-full rounded-full ${
                              pd.is_healthy ? 'bg-[#16A34A]' : 'bg-[#EA580C]'
                            }`}
                            style={{ width: `${Math.round(pd.confidence * 100)}%` }}
                          />
                        </div>
                      </div>
                    </div>

                    {pd.predictions?.length > 1 && (
                      <div className="space-y-2 pt-1">
                        <div className="text-[13.5px] font-medium text-slate-800">
                          Top PlantVillage Class Probabilities
                        </div>
                        <div className="space-y-2">
                          {pd.predictions.slice(0, 4).map((p) => (
                            <div key={p.rank} className="space-y-1">
                              <div className="flex justify-between text-[13px]">
                                <span className="text-slate-800 font-medium">
                                  {p.plant_species} — {p.disease_name}
                                </span>
                                <span className="font-mono text-slate-600">
                                  {(p.confidence * 100).toFixed(1)}%
                                </span>
                              </div>
                              <div className="h-1.5 bg-slate-100 rounded-full overflow-hidden">
                                <div
                                  className="h-full bg-slate-700 rounded-full"
                                  style={{ width: `${Math.round(p.confidence * 100)}%` }}
                                />
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </ModuleCard>
          )}

          {/* 5 & 6: Object Detection Results & Segmentation Results */}
          {(visionResult.object_detection || visionResult.segmentation) && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              {visionResult.object_detection && (
                <ModuleCard
                  moduleId="vision"
                  icon={Sparkles}
                  title="3. Generic Object Detection Results (YOLOv8 COCO)"
                  subtitle="Detects 80 general COCO object categories (distinct from plant disease diagnosis)"
                >
                  <div className="p-5 space-y-3.5">
                    {visionResult.object_detection.status === 'error' ? (
                      <ErrorBanner
                        message={`Object detection failed independently: ${visionResult.object_detection.error}`}
                      />
                    ) : visionResult.object_detection.status === 'pretrained_model_required' ? (
                      <p className="text-[13.5px] text-amber-800">
                        Object detection weights were unavailable right now, so no bounding boxes were fabricated.
                      </p>
                    ) : (
                      <>
                        {visionResult.object_detection.annotated_image_base64_png && (
                          <img
                            src={`data:image/png;base64,${visionResult.object_detection.annotated_image_base64_png}`}
                            alt="YOLOv8 annotated objects"
                            className="max-h-64 w-full object-contain rounded-lg bg-[#F4F6FA] border border-slate-100"
                          />
                        )}
                        {visionResult.object_detection.detections?.length > 0 ? (
                          <table className="min-w-full text-left text-[13.5px]">
                            <thead className="border-b border-slate-200 text-slate-500 text-[12.5px]">
                              <tr>
                                <th className="py-2 font-medium">Detected COCO Object</th>
                                <th className="py-2 font-medium text-right">Confidence</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-100">
                              {visionResult.object_detection.detections.map((d, i) => (
                                <tr key={i}>
                                  <td className="py-2 font-medium text-slate-900">{d.label}</td>
                                  <td className="py-2 font-mono text-right text-slate-700">
                                    {(d.confidence * 100).toFixed(1)}%
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        ) : (
                          <p className="text-[13.5px] text-slate-600">
                            {visionResult.object_detection.message ||
                              'No generic COCO objects exceeded the confidence threshold.'}
                          </p>
                        )}
                        {visionResult.object_detection.disclaimer && (
                          <p className="text-[12px] text-slate-500">
                            {visionResult.object_detection.disclaimer}
                          </p>
                        )}
                      </>
                    )}
                  </div>
                </ModuleCard>
              )}

              {visionResult.segmentation && (
                <ModuleCard
                  moduleId="vision"
                  icon={Eye}
                  title="4. Image Segmentation Results (DeepLabV3)"
                  subtitle="Pixel-level semantic overlay aligned with original image dimensions"
                >
                  <div className="p-5 space-y-3.5">
                    {visionResult.segmentation.status === 'error' ? (
                      <ErrorBanner
                        message={`Image segmentation failed independently: ${visionResult.segmentation.error}`}
                      />
                    ) : visionResult.segmentation.status === 'pretrained_model_required' ? (
                      <p className="text-[13.5px] text-amber-800">
                        {visionResult.segmentation.summary}
                      </p>
                    ) : (
                      <>
                        {visionResult.segmentation.segmentation_overlay_base64_png && (
                          <img
                            src={`data:image/png;base64,${visionResult.segmentation.segmentation_overlay_base64_png}`}
                            alt="DeepLabV3 segmentation overlay"
                            className="max-h-64 w-full object-contain rounded-lg bg-[#F4F6FA] border border-slate-100"
                          />
                        )}
                        <p className="text-[13.5px] text-slate-600 leading-[1.55]">
                          {visionResult.segmentation.summary}
                        </p>
                        <div className="flex flex-wrap gap-2">
                          {(visionResult.segmentation.regions || []).slice(0, 8).map((r) => (
                            <span
                              key={r.class_id}
                              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-slate-50 border border-slate-200 text-[12.5px] font-medium text-slate-800"
                            >
                              {r.color_hex && (
                                <span
                                  className="w-2.5 h-2.5 rounded-full shrink-0 border border-slate-300"
                                  style={{ backgroundColor: r.color_hex }}
                                />
                              )}
                              {r.label}: {r.coverage_percentage}%
                            </span>
                          ))}
                        </div>
                      </>
                    )}
                  </div>
                </ModuleCard>
              )}
            </div>
          )}

          {/* 7 & 8: Disease Symptoms & Treatment and Prevention Recommendations */}
          {pd?.status === 'completed' && pd.recommendations && (
            <ModuleCard
              moduleId="vision"
              icon={Sprout}
              title="5. Disease Symptoms, Causes & Agricultural Recommendations"
              subtitle={`${pd.plant_species} — ${pd.disease_name}`}
            >
              <div className="p-5 space-y-5">
                <div className="p-4 rounded-xl bg-[#F4F6FA] border border-slate-200 space-y-1.5">
                  <div className="text-[14px] font-semibold text-slate-900">Disease Overview</div>
                  <p className="text-[14px] text-slate-700 leading-[1.6]">
                    {pd.recommendations.disease_description}
                  </p>
                  <p className="text-[13px] text-slate-600">
                    <span className="font-medium text-slate-800">Pathogen / Cause: </span>
                    {pd.recommendations.pathogen_or_cause}
                  </p>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="border border-slate-200 rounded-xl p-4 space-y-2">
                    <h3 className="text-[15px] font-semibold text-slate-900">Visible Symptoms</h3>
                    <ul className="list-disc pl-5 space-y-1.5 text-[14px] text-slate-700 leading-[1.55]">
                      {(pd.recommendations.symptoms || []).map((item, idx) => (
                        <li key={idx}>{item}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="border border-slate-200 rounded-xl p-4 space-y-2">
                    <h3 className="text-[15px] font-semibold text-slate-900">Possible Causes</h3>
                    <ul className="list-disc pl-5 space-y-1.5 text-[14px] text-slate-700 leading-[1.55]">
                      {(pd.recommendations.possible_causes || []).map((item, idx) => (
                        <li key={idx}>{item}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="border border-slate-200 rounded-xl p-4 space-y-2">
                    <h3 className="text-[15px] font-semibold text-slate-900">
                      Treatment &amp; Management Guidance
                    </h3>
                    <ul className="list-disc pl-5 space-y-1.5 text-[14px] text-slate-700 leading-[1.55]">
                      {(pd.recommendations.treatment_guidance || []).map((item, idx) => (
                        <li key={idx}>{item}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="border border-slate-200 rounded-xl p-4 space-y-2">
                    <h3 className="text-[15px] font-semibold text-slate-900">
                      Prevention &amp; Best Practices
                    </h3>
                    <ul className="list-disc pl-5 space-y-1.5 text-[14px] text-slate-700 leading-[1.55]">
                      {[
                        ...(pd.recommendations.prevention_methods || []),
                        ...(pd.recommendations.agricultural_best_practices || []),
                      ].map((item, idx) => (
                        <li key={idx}>{item}</li>
                      ))}
                    </ul>
                  </div>
                </div>

                <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2 text-[12.5px] text-slate-600 leading-[1.55]">
                  <div className="flex items-start gap-2">
                    <Info className="w-4 h-4 text-slate-500 shrink-0 mt-0.5" />
                    <p>{pd.recommendations.disclaimer}</p>
                  </div>
                  {pd.recommendations.references?.length > 0 && (
                    <div className="pl-6 text-[12px] text-slate-500">
                      <span className="font-medium text-slate-700">Extension References: </span>
                      {pd.recommendations.references.join(' • ')}
                    </div>
                  )}
                </div>
              </div>
            </ModuleCard>
          )}

          {/* General ImageNet-1K Classification (Only shown for non-leaf / explicit general classification) */}
          {showGeneralClassificationCard && (
            <ModuleCard
              moduleId="vision"
              icon={Eye}
              title="General Image Classification (ImageNet-1K)"
              subtitle="General-purpose object/scene labels (not intended for plant disease diagnosis)"
            >
              <div className="p-5 space-y-3">
                {(visionResult.classification.predictions || []).map((p) => (
                  <div key={p.rank} className="space-y-1">
                    <div className="flex justify-between text-[13.5px]">
                      <span className="font-medium text-slate-900">{p.label}</span>
                      <span className="font-mono text-slate-600">
                        {(p.confidence * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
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

          <AdvancedSection title="Technical Details (Models executed, coordinates & visual embedding)">
            <div className="space-y-2.5 text-[13px] text-slate-600">
              {pd && (
                <div>
                  Plant Disease Classifier:{' '}
                  <span className="font-mono text-[12px]">{pd.model}</span> (leaf confidence:{' '}
                  {pd.leaf_validation?.leaf_confidence ?? 'N/A'})
                </div>
              )}
              {visionResult.classification && (
                <div>
                  General Image Classifier:{' '}
                  <span className="font-mono text-[12px]">{visionResult.classification.model}</span>
                </div>
              )}
              {visionResult.object_detection && (
                <div>
                  Object Detector:{' '}
                  <span className="font-mono text-[12px]">{visionResult.object_detection.model}</span>
                  {visionResult.object_detection.detections?.length > 0 && (
                    <pre className="mt-1.5 bg-[#F4F6FA] border border-slate-200 rounded-lg p-3 text-[12px] overflow-x-auto">
                      {JSON.stringify(visionResult.object_detection.detections, null, 2)}
                    </pre>
                  )}
                </div>
              )}
              {visionResult.features && (
                <div className="font-mono text-[12px] bg-[#F4F6FA] border border-slate-200 rounded-lg p-3">
                  {visionResult.features.model} embedding dim={visionResult.features.embedding_dim},
                  norm={visionResult.features.l2_norm}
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
            <p className="text-[13px] text-slate-600">
              Sampled {videoResult.video_metadata.sampled_frames} frame(s) (
              {videoResult.video_metadata.duration_seconds ?? 'N/A'}s clip).
            </p>
          </PlainSummaryBox>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {videoResult.frames.map((fr) => (
              <div
                key={fr.frame_index}
                className="bg-white border border-slate-200 rounded-xl shadow-sm p-4 space-y-2.5"
              >
                <div className="flex justify-between text-[12.5px] text-slate-500">
                  <span className="font-medium text-slate-800">Frame #{fr.frame_index}</span>
                  <span>{fr.timestamp_sec !== null ? `${fr.timestamp_sec}s` : ''}</span>
                </div>
                <img
                  src={`data:image/png;base64,${fr.frame_base64_png}`}
                  alt={`Snapshot ${fr.frame_index}`}
                  className="w-full h-44 object-contain rounded-lg bg-[#F4F6FA]"
                />
                <div className="text-[12.5px] font-medium text-slate-700">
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
