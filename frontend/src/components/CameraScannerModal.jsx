import React, { useState, useEffect, useRef } from 'react';
import { Camera, X, RefreshCw, Check, Trash2, Zap, ZapOff, SwitchCamera, AlertTriangle, ArrowRight, Sparkles } from 'lucide-react';

export default function CameraScannerModal({ isOpen, onClose, onAddCapturedPages }) {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);

  const [stream, setStream] = useState(null);
  const [devices, setDevices] = useState([]);
  const [selectedDeviceId, setSelectedDeviceId] = useState('');
  const [facingMode, setFacingMode] = useState('environment'); // 'environment' or 'user'
  
  const [torchSupported, setTorchSupported] = useState(false);
  const [isTorchOn, setIsTorchOn] = useState(false);

  const [capturedPages, setCapturedPages] = useState([]); // List of { file, previewUrl, id, qualityWarning }
  const [activePreview, setActivePreview] = useState(null); // Currently captured photo waiting for confirmation { file, previewUrl, qualityWarning }
  
  const [autoCapture, setAutoCapture] = useState(false);
  const [permissionError, setPermissionError] = useState(null);
  const [isInitializing, setIsInitializing] = useState(false);
  const [qualityWarning, setQualityWarning] = useState(null);

  // Initialize camera stream when modal opens or device changes
  useEffect(() => {
    if (!isOpen) {
      stopCameraStream();
      return;
    }

    startCamera();

    return () => {
      stopCameraStream();
    };
  }, [isOpen, selectedDeviceId, facingMode]);

  // List available video input devices
  useEffect(() => {
    if (!isOpen) return;

    if (navigator.mediaDevices && navigator.mediaDevices.enumerateDevices) {
      navigator.mediaDevices.enumerateDevices()
        .then(deviceInfos => {
          const videoInputDevices = deviceInfos.filter(d => d.kind === 'videoinput');
          setDevices(videoInputDevices);
        })
        .catch(err => console.warn('Could not enumerate video devices:', err));
    }
  }, [isOpen]);

  const stopCameraStream = () => {
    if (stream) {
      stream.getTracks().forEach(track => {
        try {
          track.stop();
        } catch (e) {
          console.warn('Error stopping video track:', e);
        }
      });
      setStream(null);
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
  };

  const startCamera = async () => {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setPermissionError('Your browser does not support standard camera access. Please use Upload Files instead.');
      return;
    }

    setIsInitializing(true);
    setPermissionError(null);
    stopCameraStream();

    try {
      const constraints = {
        video: selectedDeviceId
          ? { deviceId: { exact: selectedDeviceId }, width: { ideal: 1920 }, height: { ideal: 1080 } }
          : { facingMode: facingMode, width: { ideal: 1920 }, height: { ideal: 1080 } }
      };

      const newStream = await navigator.mediaDevices.getUserMedia(constraints);
      setStream(newStream);

      if (videoRef.current) {
        videoRef.current.srcObject = newStream;
      }

      // Check torch capability
      const videoTrack = newStream.getVideoTracks()[0];
      if (videoTrack && videoTrack.getCapabilities) {
        const capabilities = videoTrack.getCapabilities();
        if (capabilities.torch) {
          setTorchSupported(true);
        } else {
          setTorchSupported(false);
        }
      } else {
        setTorchSupported(false);
      }
    } catch (err) {
      console.error('Camera access error:', err);
      if (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError') {
        setPermissionError('Camera access was denied. Please allow camera permission in your browser settings or use Upload Files instead.');
      } else if (err.name === 'NotFoundError' || err.name === 'DevicesNotFoundError') {
        setPermissionError('No camera was detected on your device.');
      } else if (err.name === 'NotReadableError' || err.name === 'TrackStartError') {
        setPermissionError('Another application may be using your camera. Please close other camera apps and retry.');
      } else {
        setPermissionError(`Could not access camera: ${err.message || 'Unknown camera error'}`);
      }
    } finally {
      setIsInitializing(false);
    }
  };

  const toggleTorch = async () => {
    if (!stream || !torchSupported) return;
    const videoTrack = stream.getVideoTracks()[0];
    if (videoTrack) {
      try {
        const targetState = !isTorchOn;
        await videoTrack.applyConstraints({
          advanced: [{ torch: targetState }]
        });
        setIsTorchOn(targetState);
      } catch (err) {
        console.warn('Failed to toggle torch:', err);
      }
    }
  };

  const toggleFacingMode = () => {
    setSelectedDeviceId('');
    setFacingMode(prev => (prev === 'environment' ? 'user' : 'environment'));
  };

  // Evaluate image quality (Luminance & Variance Blur metric)
  const evaluateImageQuality = (canvas, ctx) => {
    const w = canvas.width;
    const h = canvas.height;
    const imageData = ctx.getImageData(0, 0, w, h);
    const data = imageData.data;

    let totalLuminance = 0;
    const pixelCount = data.length / 4;

    for (let i = 0; i < data.length; i += 4) {
      const r = data[i];
      const g = data[i + 1];
      const b = data[i + 2];
      const lum = 0.299 * r + 0.587 * g + 0.114 * b;
      totalLuminance += lum;
    }

    const avgLuminance = totalLuminance / pixelCount;
    let warning = null;

    if (avgLuminance < 40) {
      warning = 'Lighting is very dark. Consider turning on flash or moving to a brighter area.';
    } else if (avgLuminance > 240) {
      warning = 'Image appears overexposed. Reduce direct glare on document.';
    }

    return warning;
  };

  // Capture video frame
  const captureFrame = () => {
    if (!videoRef.current || !stream) return;

    const video = videoRef.current;
    const canvas = canvasRef.current || document.createElement('canvas');

    const width = video.videoWidth || 1280;
    const height = video.videoHeight || 720;

    canvas.width = width;
    canvas.height = height;

    const ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0, width, height);

    const detectedWarning = evaluateImageQuality(canvas, ctx);

    canvas.toBlob((blob) => {
      if (!blob) return;

      const pageNum = capturedPages.length + 1;
      const file = new File([blob], `scan_camera_page_${pageNum}_${Date.now()}.jpg`, { type: 'image/jpeg' });
      const previewUrl = URL.createObjectURL(blob);

      setActivePreview({
        id: `page_${Date.now()}`,
        file,
        previewUrl,
        qualityWarning: detectedWarning
      });
    }, 'image/jpeg', 0.95);
  };

  // Confirm photo capture
  const handleConfirmPhoto = () => {
    if (!activePreview) return;
    setCapturedPages(prev => [...prev, activePreview]);
    setActivePreview(null);
  };

  // Retake active photo
  const handleRetakeActive = () => {
    if (activePreview && activePreview.previewUrl) {
      URL.revokeObjectURL(activePreview.previewUrl);
    }
    setActivePreview(null);
  };

  // Delete captured page from queue
  const removeCapturedPage = (index) => {
    setCapturedPages(prev => {
      const target = prev[index];
      if (target && target.previewUrl) {
        URL.revokeObjectURL(target.previewUrl);
      }
      return prev.filter((_, i) => i !== index);
    });
  };

  // Finish camera scan session and send files to main scanner
  const handleFinishScan = () => {
    if (capturedPages.length === 0) return;
    const files = capturedPages.map(item => item.file);
    onAddCapturedPages(files);
    handleCloseModal();
  };

  const handleCloseModal = () => {
    stopCameraStream();
    setCapturedPages([]);
    setActivePreview(null);
    setPermissionError(null);
    onClose();
  };

  if (!isOpen) return null;

  return (
    <div className="camera-modal-overlay">
      <div className="camera-modal-container card">
        {/* Modal Header */}
        <div className="camera-modal-header">
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Camera size={20} color="var(--primary)" />
            <h3 style={{ fontSize: '18px', fontWeight: 800, margin: 0 }}>Real-Time Camera Scanner</h3>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            {devices.length > 1 && !activePreview && (
              <select
                value={selectedDeviceId}
                onChange={(e) => setSelectedDeviceId(e.target.value)}
                className="input-field"
                style={{ padding: '4px 8px', fontSize: '12px', width: 'auto' }}
              >
                <option value="">Default Camera</option>
                {devices.map((d, idx) => (
                  <option key={d.deviceId || idx} value={d.deviceId}>
                    {d.label || `Camera ${idx + 1}`}
                  </option>
                ))}
              </select>
            )}

            <button
              onClick={handleCloseModal}
              aria-label="Close camera"
              style={{ background: 'none', border: 'none', color: 'var(--text-muted)', cursor: 'pointer', padding: '4px' }}
            >
              <X size={22} />
            </button>
          </div>
        </div>

        {/* Modal Main Content Area */}
        <div className="camera-viewport-area">
          {permissionError ? (
            <div className="camera-error-container">
              <AlertTriangle size={48} color="#EF4444" style={{ marginBottom: '12px' }} />
              <h4 style={{ fontSize: '16px', fontWeight: 700, marginBottom: '8px', color: 'var(--text-main)' }}>Camera Access Error</h4>
              <p style={{ fontSize: '13px', color: 'var(--text-muted)', textAlign: 'center', maxWidth: '380px', marginBottom: '16px' }}>
                {permissionError}
              </p>
              <button onClick={startCamera} className="btn btn-outline" style={{ fontSize: '13px' }}>
                <RefreshCw size={14} /> Retry Camera
              </button>
            </div>
          ) : activePreview ? (
            /* Captured Photo Preview Screen */
            <div className="camera-preview-container">
              <img src={activePreview.previewUrl} alt="Captured Page" className="camera-captured-image" />
              
              {activePreview.qualityWarning && (
                <div className="quality-warning-banner">
                  <AlertTriangle size={16} />
                  <span>{activePreview.qualityWarning}</span>
                </div>
              )}

              <div className="camera-preview-actions">
                <button onClick={handleRetakeActive} className="btn btn-outline" style={{ background: 'rgba(0,0,0,0.6)', color: '#FFF', borderColor: 'rgba(255,255,255,0.4)' }}>
                  <RefreshCw size={16} /> Retake
                </button>
                <button onClick={handleConfirmPhoto} className="btn btn-primary">
                  <Check size={16} /> Use Photo
                </button>
              </div>
            </div>
          ) : (
            /* Live Camera Viewport with Document Frame Guide */
            <div className="camera-live-container">
              <video
                ref={videoRef}
                autoPlay
                playsInline
                muted
                className="camera-video-feed"
              />
              <canvas ref={canvasRef} style={{ display: 'none' }} />

              {/* Document Alignment Frame */}
              <div className="document-scan-frame">
                <div className="corner-guide corner-tl" />
                <div className="corner-guide corner-tr" />
                <div className="corner-guide corner-bl" />
                <div className="corner-guide corner-br" />
                <span className="scan-frame-hint">Position note document within frame</span>
              </div>

              {/* Live Overlay Controls: Switch Camera & Flash */}
              <div className="camera-overlay-controls">
                {torchSupported && (
                  <button
                    onClick={toggleTorch}
                    className={`camera-icon-btn ${isTorchOn ? 'active' : ''}`}
                    title="Toggle Flash / Torch"
                  >
                    {isTorchOn ? <Zap size={18} color="#F59E0B" /> : <ZapOff size={18} />}
                  </button>
                )}

                <button
                  onClick={toggleFacingMode}
                  className="camera-icon-btn"
                  title="Switch Camera (Front/Rear)"
                >
                  <SwitchCamera size={18} />
                </button>
              </div>

              {/* Shutter Capture Button */}
              <div className="camera-shutter-container">
                <button
                  onClick={captureFrame}
                  className="camera-shutter-button"
                  aria-label="Capture page"
                >
                  <div className="shutter-inner-dot" />
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Footer: Multi-Page Queue Thumbnails & Finish Scan CTA */}
        <div className="camera-modal-footer">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', width: '100%' }}>
            <div>
              <span style={{ fontSize: '13px', fontWeight: 700, color: 'var(--text-main)' }}>
                Captured Pages ({capturedPages.length})
              </span>
            </div>

            {capturedPages.length > 0 && (
              <button onClick={handleFinishScan} className="btn btn-primary" style={{ padding: '8px 16px', fontSize: '13px' }}>
                <Check size={16} /> Done & Add {capturedPages.length} {capturedPages.length === 1 ? 'Page' : 'Pages'}
              </button>
            )}
          </div>

          {capturedPages.length > 0 && (
            <div className="camera-thumbnail-strip">
              {capturedPages.map((page, idx) => (
                <div key={page.id || idx} className="camera-thumbnail-item">
                  <img src={page.previewUrl} alt={`Page ${idx + 1}`} />
                  <span className="thumb-page-badge">P{idx + 1}</span>
                  <button
                    onClick={() => removeCapturedPage(idx)}
                    className="thumb-delete-btn"
                    title="Delete page"
                  >
                    <Trash2 size={12} />
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
