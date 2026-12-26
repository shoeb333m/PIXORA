
import { useEffect, useRef, useState } from 'react'
import {
  ArrowDownToLine, ArrowRight, Check, CircleHelp, FileImage, Film,
  Image as ImageIcon, LoaderCircle, Menu, MousePointer2, RefreshCw,
  Sparkles, Upload, X,
} from 'lucide-react'

const API = import.meta.env.DEV
  ? 'http://127.0.0.1:8000'
  : 'https://pixora-backend-2jj8.onrender.com'

const IMAGE_EXTS = [
  'jpg', 'jpeg', 'jpe', 'jfif', 'jif', 'png', 'apng', 'webp',
  'gif', 'bmp', 'tif', 'tiff', 'heic', 'heif', 'avif',
  'ico', 'icns', 'tga', 'pcx', 'ppm', 'pgm', 'pbm', 'pnm', 'dds',
]

const VIDEO_EXTS = [
  'mp4', 'm4v', 'mov', 'avi', 'mkv', 'webm', 'wmv', 'flv',
  'f4v', '3gp', '3g2', 'mpeg', 'mpg', 'mpe', 'm1v', 'm2v',
  'mts', 'm2ts', 'ts', 'vob', 'ogv', 'ogg', 'asf', 'mxf',
]

const ACCEPTED_EXTS = [...IMAGE_EXTS, ...VIDEO_EXTS]
const ACCEPT_ATTRIBUTE = ACCEPTED_EXTS.map(ext => `.${ext}`).join(',')

const effects = [
  { id: 'ascii', name: 'ASCII', detail: 'Portraits built from characters', tag: 'SIGNATURE', icon: 'Aa' },
  { id: 'pixel', name: 'Pixel mono', detail: 'Crisp black & white blocks', tag: 'RETRO', icon: '▦' },
  { id: 'color', name: 'Color pixels', detail: 'A mosaic of sampled colors', tag: 'VIBRANT', icon: '▧' },
  { id: 'dither', name: 'Dither', detail: 'Classic print-like texture', tag: 'CLASSIC', icon: '⠿' },
]

function getExtension(filename = '') {
  return filename.split('.').pop()?.toLowerCase() || ''
}

function App() {
  const inputRef = useRef(null)
  const [file, setFile] = useState(null)
  const [originalUrl, setOriginalUrl] = useState('')
  const [effect, setEffect] = useState('ascii')
  const [strength, setStrength] = useState(65)
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [dragging, setDragging] = useState(false)
  const [mobileMenu, setMobileMenu] = useState(false)

  useEffect(() => () => {
    if (originalUrl) URL.revokeObjectURL(originalUrl)
  }, [originalUrl])

  const extension = file ? getExtension(file.name) : ''
  const isVideo = file ? VIDEO_EXTS.includes(extension) : false

  function chooseFile(next) {
    if (!next) return

    const ext = getExtension(next.name)

    if (!ACCEPTED_EXTS.includes(ext)) {
      setError('Unsupported format. Please choose a supported image or video file.')
      return
    }

    if (next.size > 100 * 1024 * 1024) {
      setError('The maximum upload size is 100 MB.')
      return
    }

    if (next.size === 0) {
      setError('This file is empty. Please choose another file.')
      return
    }

    setError('')
    setResult(null)
    setFile(next)

    setOriginalUrl(previous => {
      if (previous) URL.revokeObjectURL(previous)
      return URL.createObjectURL(next)
    })
  }

  async function transform() {
    if (!file) {
      setError('Upload an image or video to get started.')
      return
    }

    setBusy(true)
    setError('')
    setResult(null)

    const body = new FormData()
    body.append('file', file)
    body.append('effect', effect)
    body.append('strength', String(strength))

    try {
      const response = await fetch(`${API}/api/process`, {
        method: 'POST',
        body,
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Something went wrong while processing your file.')
      }

      setResult({
        ...data,
        url: `${API}/outputs/${data.filename}`,
      })
    } catch (err) {
      setError(
        err.message.includes('Failed to fetch')
          ? 'Cannot reach PIXORA backend. Please try again in a moment.'
          : err.message
      )
    } finally {
      setBusy(false)
    }
  }

  function reset() {
    setFile(null)
    setResult(null)
    setError('')
    setStrength(65)

    if (originalUrl) URL.revokeObjectURL(originalUrl)
    setOriginalUrl('')

    if (inputRef.current) inputRef.current.value = ''
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#top" aria-label="PIXORA home">
          <span className="brand-mark"><span /></span>
          <span>PIXORA<span className="brand-dot">.</span></span>
        </a>

        <nav className={mobileMenu ? 'nav-links open' : 'nav-links'}>
          <a className="nav-active" href="#studio" onClick={() => setMobileMenu(false)}>Studio</a>
          <a href="#effects" onClick={() => setMobileMenu(false)}>Effects</a>
          <a href="#about" onClick={() => setMobileMenu(false)}>About</a>
        </nav>

        <div className="top-actions">
          <span className="local-pill"><span className="status-dot" /> LOCAL STUDIO</span>
          <button className="menu-button" onClick={() => setMobileMenu(!mobileMenu)} aria-label="Toggle menu">
            <Menu size={20} />
          </button>
        </div>
      </header>

      <main id="top">
        <section className="hero" id="studio">
          <div className="hero-copy">
            <div className="eyebrow"><Sparkles size={13} /> A NEW WAY TO SEE YOUR MEDIA</div>
            <h1>Make your media<br /><span>look different.</span></h1>
            <p className="hero-description">
              Turn photos and videos into expressive digital art. Choose a style, tune the details, and make it yours.
            </p>
            <div className="hero-meta">
              <span><ImageIcon size={14} /> IMAGES</span><i />
              <span><Film size={14} /> VIDEO</span><i />
              <span><Sparkles size={14} /> 4 EFFECTS</span>
            </div>
          </div>

          <div className="hero-art" aria-label="Abstract pixel art illustration">
            <div className="art-glow" />
            <div className="art-grid">
              {Array.from({ length: 100 }, (_, i) => <span key={i} style={{ '--i': i }} />)}
            </div>
            <div className="art-caption">
              <span>FIG. 01</span><span>PIXEL STUDY / 2026</span>
            </div>
          </div>
        </section>

        <section className="workspace" id="effects">
          <div className="section-heading">
            <div>
              <div className="eyebrow muted">THE WORKSPACE</div>
              <h2>Create something <em>unexpected.</em></h2>
            </div>
            <span className="step-label">01 — 03 <span> / STUDIO</span></span>
          </div>

          <div className="studio-grid">
            <aside className="control-panel">
              <div className="panel-title">
                <span className="number">01</span>
                <div><h3>Choose your media</h3><p>Images, animations or videos</p></div>
              </div>

              <input
                ref={inputRef}
                type="file"
                accept={ACCEPT_ATTRIBUTE}
                hidden
                onChange={e => chooseFile(e.target.files?.[0])}
              />

              {!file ? (
                <button
                  className={`dropzone ${dragging ? 'dragging' : ''}`}
                  onClick={() => inputRef.current?.click()}
                  onDragOver={e => { e.preventDefault(); setDragging(true) }}
                  onDragLeave={() => setDragging(false)}
                  onDrop={e => {
                    e.preventDefault()
                    setDragging(false)
                    chooseFile(e.dataTransfer.files?.[0])
                  }}
                >
                  <span className="upload-icon"><Upload size={21} /></span>
                  <strong>Drop your file here</strong>
                  <span>or <u>browse files</u></span>
                  <small>JPG, JFIF, PNG, APNG, WEBP, GIF, BMP, TIFF, HEIC, HEIF, AVIF + more · MP4, MOV, AVI, MKV, WEBM + more · MAX 100 MB</small>
                </button>
              ) : (
                <div className="file-card">
                  <div className="file-icon">{isVideo ? <Film /> : <FileImage />}</div>
                  <div className="file-info">
                    <strong>{file.name}</strong>
                    <span>{(file.size / (1024 * 1024)).toFixed(2)} MB · {isVideo ? 'VIDEO' : 'IMAGE'}</span>
                  </div>
                  <button className="icon-button" onClick={reset} aria-label="Remove file">
                    <X size={17} />
                  </button>
                </div>
              )}

              <div className="panel-divider" />

              <div className="panel-title">
                <span className="number">02</span>
                <div><h3>Select an effect</h3><p>Pick the visual language</p></div>
              </div>

              <div className="effect-list">
                {effects.map(item => (
                  <button
                    key={item.id}
                    className={`effect-option ${effect === item.id ? 'selected' : ''}`}
                    onClick={() => { setEffect(item.id); setResult(null) }}
                  >
                    <span className={`effect-symbol ${item.id}`}>{item.icon}</span>
                    <span className="effect-copy">
                      <strong>{item.name}</strong>
                      <small>{item.detail}</small>
                    </span>
                    <span className="effect-tag">{item.tag}</span>
                    {effect === item.id && <Check className="selected-check" size={15} />}
                  </button>
                ))}
              </div>

              <div className="panel-divider" />

              <div className="panel-title compact">
                <span className="number">03</span>
                <div><h3>Fine-tune</h3><p>Adjust the visual intensity</p></div>
              </div>

              <div className="slider-head">
                <label htmlFor="strength">Effect strength</label>
                <strong>{strength}<small>%</small></strong>
              </div>

              <input
                id="strength"
                className="range"
                type="range"
                min="10"
                max="100"
                value={strength}
                onChange={e => { setStrength(Number(e.target.value)); setResult(null) }}
                style={{ '--progress': `${(strength - 10) / 90 * 100}%` }}
              />

              <div className="range-labels"><span>SUBTLE</span><span>INTENSE</span></div>

              <button className="process-button" onClick={transform} disabled={busy || !file}>
                {busy
                  ? <><LoaderCircle className="spin" size={17} /> Processing...</>
                  : <><Sparkles size={17} /> Generate artwork <ArrowRight size={17} /></>}
              </button>

              <p className="privacy-note"><span /> Your files are processed by PIXORA's hosted server.</p>
            </aside>

            <section className="preview-panel">
              <div className="preview-top">
                <div>
                  <span className="preview-kicker">LIVE CANVAS</span>
                  <h3>Preview <span>workspace</span></h3>
                </div>
                <div className="preview-tools">
                  <span className="canvas-label">{result ? 'RESULT READY' : 'AWAITING INPUT'}</span>
                  <button className="icon-button" onClick={reset} title="Reset workspace">
                    <RefreshCw size={16} />
                  </button>
                </div>
              </div>

              <div className={`preview-stage ${!file ? 'empty' : ''}`}>
                {!file ? (
                  <div className="empty-state">
                    <div className="empty-orb"><MousePointer2 size={25} /></div>
                    <strong>Your canvas is waiting.</strong>
                    <p>Upload a photo or video to see it here.</p>
                    <button onClick={() => inputRef.current?.click()}>
                      Choose a file <ArrowRight size={15} />
                    </button>
                  </div>
                ) : (
                  <div className="preview-columns">
                    <div className="preview-item">
                      <div className="preview-label"><span>ORIGINAL</span><span>01</span></div>
                      <div className="media-frame">
                        {isVideo
                          ? <video src={originalUrl} controls muted playsInline />
                          : <img src={originalUrl} alt="Original upload" />}
                      </div>
                    </div>

                    <div className="preview-item">
                      <div className="preview-label">
                        <span>PIXORA OUTPUT</span>
                        <span>{result ? <b className="ready-dot">READY</b> : '02'}</span>
                      </div>
                      <div className="media-frame output-frame">
                        {result
                          ? (isVideo
                            ? <video src={result.url} controls playsInline key={result.url} />
                            : <img src={result.url} alt="Processed artwork" />)
                          : (
                            <div className="output-placeholder">
                              <div className="placeholder-mark">P<span>.</span></div>
                              <span>{busy ? 'TRANSFORMING YOUR MEDIA' : 'YOUR ARTWORK APPEARS HERE'}</span>
                              <small>{busy ? 'This may take a little while for video.' : 'Choose an effect and generate to begin.'}</small>
                            </div>
                          )}
                      </div>
                    </div>
                  </div>
                )}
              </div>

              <div className="preview-footer">
                <span><span className="footer-dot" /> {busy ? 'RENDERING' : result ? 'RENDER COMPLETE' : 'READY TO CREATE'}</span>
                {result && (
                  <a className="download-button" href={result.url} download={result.filename}>
                    <ArrowDownToLine size={16} /> Download result
                  </a>
                )}
              </div>

              {result?.note && <p className="notice">{result.note}</p>}

              {error && (
                <div className="error-message">
                  <CircleHelp size={17} />
                  <span>{error}</span>
                  <button onClick={() => setError('')}><X size={15} /></button>
                </div>
              )}
            </section>
          </div>
        </section>

        <section className="bottom-strip" id="about">
          <div>
            <span className="eyebrow muted">BUILT FOR EXPERIMENTATION</span>
            <h2>Every frame has a <em>new perspective.</em></h2>
          </div>
          <p>PIXORA is a small creative studio for turning everyday media into something unexpected. Made to experiment, explore, and share.</p>
          <div className="strip-mark">PX<span>—</span>01</div>
        </section>
      </main>

      <footer>
        <a className="brand footer-brand" href="#top">
          <span className="brand-mark"><span /></span>
          <span>PIXORA<span className="brand-dot">.</span></span>
        </a>
        <span>CREATIVE MEDIA STUDIO <i /> VERSION 1.0</span>
        <a href="#top">BACK TO TOP ↑</a>
      </footer>
    </div>
  )
}

export default App
