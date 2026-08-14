import React, { useState, useRef } from 'react';
import { Upload, FileText, FileImage, Trash2, Sparkles, Sliders, ArrowRight, XCircle, Camera, FolderPlus } from 'lucide-react';
import { api } from '../services/api';
import CameraScannerModal from '../components/CameraScannerModal';

export default function MultiPageScanner({ setActiveTab, setSelectedNote }) {
  const [title, setTitle] = useState('');
  const [subject, setSubject] = useState('Auto-Detect');
  const [topic, setTopic] = useState('Auto-Detect');
  const [processAsOneTopic, setProcessAsOneTopic] = useState(true);
  const [pageRangeMode, setPageRangeMode] = useState('all'); // 'all' or 'custom'
  const [customPageRange, setCustomPageRange] = useState('');
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [fileItems, setFileItems] = useState([]);
  
  // Camera Modal State
  const [isCameraOpen, setIsCameraOpen] = useState(false);

  // Enhancement Settings
  const [autoEnhance, setAutoEnhance] = useState(true);
  const [grayscale, setGrayscale] = useState(true);
  const [contrast, setContrast] = useState(true);
  const [denoise, setDenoise] = useState(true);
  const [deskew, setDeskew] = useState(true);
  
  // Processing & Cancel States
  const [isProcessing, setIsProcessing] = useState(false);
  const [currentStep, setCurrentStep] = useState('');
  const [isDragging, setIsDragging] = useState(false);
  const abortControllerRef = useRef(null);

  const handleFileSelect = (e) => {
    const files = Array.from(e.target.files || []);
    addFiles(files, 'upload');
  };

  const addFiles = (files, source = 'upload') => {
    if (!files.length) return;

    const newItems = files.map(file => {
      const isPdf = file.name.toLowerCase().endsWith('.pdf') || file.type === 'application/pdf';
      return {
        file,
        name: file.name,
        size: (file.size / (1024 * 1024)).toFixed(2) + ' MB',
        isPdf,
        source: source, // 'upload' or 'camera'
        previewUrl: isPdf ? null : URL.createObjectURL(file)
      };
    });

    setSelectedFiles(prev => [...prev, ...files]);
    setFileItems(prev => [...prev, ...newItems]);
  };

  const handleAddCameraPages = (cameraFiles) => {
    addFiles(cameraFiles, 'camera');
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      addFiles(Array.from(e.dataTransfer.files));
      e.dataTransfer.clearData();
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    setIsDragging(false);
  };

  const removeFile = (index) => {
    setSelectedFiles(prev => prev.filter((_, i) => i !== index));
    setFileItems(prev => prev.filter((_, i) => i !== index));
  };

  const handleCancelProcessing = () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    setIsProcessing(false);
    setCurrentStep('Processing canceled by user.');
  };

  const handleUploadAndProcess = async () => {
    if (!selectedFiles.length || isProcessing) return;

    setIsProcessing(true);
    setCurrentStep('Extracting PDF text / processing pages with OCR...');
    
    abortControllerRef.current = new AbortController();

    try {
      const formData = new FormData();
      if (title.trim()) formData.append('title', title.trim());
      formData.append('subject', subject === 'Auto-Detect' ? '' : subject.trim());
      formData.append('topic', topic === 'Auto-Detect' ? '' : topic.trim());
      formData.append('process_as_one_topic', processAsOneTopic);
      
      const effectivePageRange = pageRangeMode === 'custom' && customPageRange.trim() ? customPageRange.trim() : 'all';
      formData.append('page_range', effectivePageRange);

      selectedFiles.forEach(file => {
        formData.append('files', file);
      });

      const resNote = await api.uploadNotes(formData, { signal: abortControllerRef.current.signal });
      
      if (resNote.perf_metrics) {
        console.log('[PERF Metrics]', resNote.perf_metrics);
      }

      setSelectedNote(resNote);
      setActiveTab('ocr-workspace');
    } catch (err) {
      if (err.name === 'AbortError' || err.message?.includes('aborted')) {
        setCurrentStep('Processing aborted safely.');
      } else {
        alert(`Processing error: ${err.message}`);
      }
    } finally {
      setIsProcessing(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Header */}
      <div>
        <h2 style={{ fontSize: '24px', fontWeight: 800 }}>Multi-Page Note Scanner</h2>
        <p style={{ fontSize: '14px', color: 'var(--text-muted)' }}>
          Scan ANY handwritten notes or academic PDFs (CS, Math, Physics, Chem, Bio, Law, Economics, History, Engineering, etc.).
          Supports text PDFs, scanned handwritten PDFs, and multi-page images with automatic subject & topic detection.
        </p>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '24px' }}>
        {/* Left Column: Metadata Form + Upload Dropzone + Page Grid */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Metadata Form */}
          <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <span style={{ fontSize: '13px', fontWeight: 700, color: 'var(--primary)' }}>
                ✦ Subject & Topic Metadata (Auto-Detect Default)
              </span>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>User Override Supported</span>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr 1fr', gap: '16px' }}>
              <div>
                <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '6px' }}>
                  Note Title (Optional)
                </label>
                <input
                  type="text"
                  placeholder="Auto-generated from notes if blank"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  style={{ width: '100%', padding: '10px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)', backgroundColor: 'var(--bg-secondary)', color: 'var(--text-main)', fontSize: '13px' }}
                />
              </div>

              <div>
                <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '6px' }}>
                  Subject
                </label>
                <input
                  type="text"
                  placeholder="Auto-Detect (or type override)"
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  style={{ width: '100%', padding: '10px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)', backgroundColor: 'var(--bg-secondary)', color: 'var(--text-main)', fontSize: '13px' }}
                />
              </div>

              <div>
                <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '6px' }}>
                  Main Topic
                </label>
                <input
                  type="text"
                  placeholder="Auto-Detect (or type override)"
                  value={topic}
                  onChange={(e) => setTopic(e.target.value)}
                  style={{ width: '100%', padding: '10px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)', backgroundColor: 'var(--bg-secondary)', color: 'var(--text-main)', fontSize: '13px' }}
                />
              </div>
            </div>

            {/* PDF Page Selection Range */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '16px', paddingTop: '4px', borderTop: '1px solid var(--border-color)' }}>
              <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-muted)' }}>PDF Page Range:</span>
              <label style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '13px', cursor: 'pointer' }}>
                <input
                  type="radio"
                  name="pageRange"
                  checked={pageRangeMode === 'all'}
                  onChange={() => setPageRangeMode('all')}
                />
                All Pages
              </label>
              <label style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '13px', cursor: 'pointer' }}>
                <input
                  type="radio"
                  name="pageRange"
                  checked={pageRangeMode === 'custom'}
                  onChange={() => setPageRangeMode('custom')}
                />
                Custom Pages
              </label>
              {pageRangeMode === 'custom' && (
                <input
                  type="text"
                  placeholder="e.g. 1-10 or 1,3,5"
                  value={customPageRange}
                  onChange={(e) => setCustomPageRange(e.target.value)}
                  style={{ width: '140px', padding: '6px 10px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)', backgroundColor: 'var(--bg-secondary)', color: 'var(--text-main)', fontSize: '12px' }}
                />
              )}
            </div>

            <label style={{ display: 'flex', alignItems: 'center', gap: '10px', fontSize: '13px', cursor: 'pointer', paddingTop: '4px' }}>
              <input
                type="checkbox"
                checked={processAsOneTopic}
                onChange={(e) => setProcessAsOneTopic(e.target.checked)}
              />
              <span style={{ fontWeight: 600 }}>Process multi-page upload as ONE single topic document</span>
            </label>
          </div>

          {/* Unified Upload & Camera Dropzone Card */}
          <div 
            className="card"
            style={{
              border: `2px dashed ${isDragging ? 'var(--primary)' : 'var(--border-color)'}`,
              borderRadius: 'var(--radius-lg)',
              padding: '32px 24px',
              textAlign: 'center',
              backgroundColor: isDragging ? 'var(--primary-light)' : 'var(--bg-secondary)',
              transition: 'all var(--transition-fast)'
            }}
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
          >
            <input
              id="file-input"
              type="file"
              multiple
              accept="image/*,.jpg,.jpeg,.png,.webp,.pdf"
              onChange={handleFileSelect}
              style={{ display: 'none' }}
            />
            
            {/* File Drag & Drop Trigger Area */}
            <div
              onClick={() => document.getElementById('file-input').click()}
              style={{ cursor: 'pointer', padding: '8px' }}
            >
              <div style={{ width: '52px', height: '52px', borderRadius: '50%', backgroundColor: 'var(--primary-light)', color: 'var(--primary)', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 12px' }}>
                <Upload size={24} />
              </div>
              <h3 style={{ fontSize: '18px', fontWeight: 800, marginBottom: '6px', color: 'var(--text-main)' }}>📁 Upload Images or PDF</h3>
              <p style={{ fontSize: '13px', color: 'var(--text-muted)', marginBottom: '14px' }}>
                Drag & Drop your files here or click to browse
              </p>
              <div style={{ display: 'flex', justifyContent: 'center', gap: '8px', flexWrap: 'wrap' }}>
                <span className="badge badge-secondary" style={{ fontSize: '11px' }}>JPG</span>
                <span className="badge badge-secondary" style={{ fontSize: '11px' }}>PNG</span>
                <span className="badge badge-secondary" style={{ fontSize: '11px' }}>WEBP</span>
                <span className="badge badge-primary" style={{ fontSize: '11px' }}>📄 PDF (Text & Scanned)</span>
              </div>
            </div>

            {/* OR Divider */}
            <div className="divider-text" style={{ margin: '18px 0 16px', fontSize: '12px', fontWeight: 700 }}>
              OR
            </div>

            {/* Embedded Camera Trigger Button */}
            <div style={{ display: 'flex', justifyContent: 'center' }}>
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  setIsCameraOpen(true);
                }}
                className="btn btn-primary"
                style={{
                  padding: '12px 24px',
                  fontSize: '14px',
                  fontWeight: 700,
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '8px',
                  borderRadius: 'var(--radius-full)',
                  boxShadow: '0 4px 14px rgba(99, 102, 241, 0.25)'
                }}
              >
                <Camera size={18} /> 📷 Scan with Camera
              </button>
            </div>
          </div>

          {/* Uploaded File Items Grid */}
          {fileItems.length > 0 && (
            <div>
              <h4 style={{ fontSize: '15px', fontWeight: 700, marginBottom: '12px' }}>
                Selected Document Pages ({fileItems.length})
              </h4>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: '16px' }}>
                {fileItems.map((item, idx) => (
                  <div key={idx} className="card" style={{ padding: '10px', position: 'relative', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    <span className="badge badge-primary" style={{ position: 'absolute', top: '10px', left: '10px', zIndex: 2 }}>
                      {item.source === 'camera' ? '📷 Page ' : 'Page '}{idx + 1}
                    </span>

                    {item.isPdf ? (
                      <div style={{ width: '100%', height: '120px', backgroundColor: 'rgba(239, 68, 68, 0.1)', borderRadius: 'var(--radius-sm)', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', color: '#EF4444' }}>
                        <FileText size={36} />
                        <span style={{ fontSize: '11px', fontWeight: 700, marginTop: '4px' }}>PDF Document</span>
                      </div>
                    ) : (
                      <img src={item.previewUrl} alt={item.name} style={{ width: '100%', height: '120px', objectFit: 'cover', borderRadius: 'var(--radius-sm)' }} />
                    )}

                    <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
                      <span style={{ fontSize: '12px', fontWeight: 700, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }} title={item.name}>
                        {item.name}
                      </span>
                      <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                        {item.source === 'camera' ? '📷 Camera Scan' : item.size}
                      </span>
                    </div>

                    <button
                      onClick={() => removeFile(idx)}
                      style={{ position: 'absolute', top: '10px', right: '10px', backgroundColor: 'rgba(0,0,0,0.6)', color: '#FFF', padding: '4px', borderRadius: '50%', border: 'none', cursor: 'pointer' }}
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right Column: Preprocessing & Process CTA */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <div className="card">
            <h4 style={{ fontSize: '16px', fontWeight: 700, marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Sliders size={18} color="var(--primary)" /> Image & PDF Preprocessing
            </h4>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <label style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '13px', cursor: 'pointer' }}>
                <span>Auto Enhance Contrast</span>
                <input type="checkbox" checked={autoEnhance} onChange={(e) => setAutoEnhance(e.target.checked)} />
              </label>

              <label style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '13px', cursor: 'pointer' }}>
                <span>Grayscale Conversion</span>
                <input type="checkbox" checked={grayscale} onChange={(e) => setGrayscale(e.target.checked)} />
              </label>

              <label style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '13px', cursor: 'pointer' }}>
                <span>Denoising Filter</span>
                <input type="checkbox" checked={denoise} onChange={(e) => setDenoise(e.target.checked)} />
              </label>

              <label style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '13px', cursor: 'pointer' }}>
                <span>Automatic Deskewing</span>
                <input type="checkbox" checked={deskew} onChange={(e) => setDeskew(e.target.checked)} />
              </label>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            <button
              onClick={handleUploadAndProcess}
              disabled={!selectedFiles.length || isProcessing}
              className="btn btn-primary"
              style={{ width: '100%', padding: '14px', fontSize: '15px' }}
            >
              {isProcessing ? (
                <span style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Sparkles className="spin" size={18} /> Processing Document...
                </span>
              ) : (
                <span style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  Process Document <ArrowRight size={18} />
                </span>
              )}
            </button>

            {isProcessing && (
              <button
                onClick={handleCancelProcessing}
                className="btn btn-outline"
                style={{ width: '100%', padding: '10px', fontSize: '13px', color: '#EF4444', borderColor: '#EF4444' }}
              >
                <XCircle size={16} /> Cancel Processing
              </button>
            )}
          </div>

          {isProcessing && (
            <div className="card" style={{ background: 'var(--primary-light)', border: '1px solid var(--primary)' }}>
              <p style={{ fontSize: '13px', fontWeight: 600, color: 'var(--primary)', marginBottom: '4px' }}>
                ⚡ Document Pipeline Active
              </p>
              <p style={{ fontSize: '12px', color: 'var(--text-main)' }}>{currentStep}</p>
            </div>
          )}
        </div>
      </div>

      {/* Real-Time Camera Scanner Modal */}
      <CameraScannerModal
        isOpen={isCameraOpen}
        onClose={() => setIsCameraOpen(false)}
        onAddCapturedPages={handleAddCameraPages}
      />
    </div>
  );
}
