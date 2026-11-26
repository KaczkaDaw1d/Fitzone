import React, { useEffect, useRef, useState } from 'react';
import { Camera, LoaderCircle, Trash2 } from 'lucide-react';

export function AccountAvatar({ url, name, large = false }) {
  const [failed, setFailed] = useState(false);
  useEffect(() => setFailed(false), [url]);
  return <span className={large ? 'member-avatar large' : 'member-avatar'}>
    {url && !failed ? <img src={url} alt={`Awatar: ${name}`} onError={() => setFailed(true)}/> : <span aria-label={`Awatar: ${name}`}>{name?.trim().charAt(0).toUpperCase() || 'F'}</span>}
  </span>;
}

export default function AvatarEditor({ user, avatarUrl, api, onChanged }) {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const input = useRef(null);
  useEffect(() => {
    if (!file) { setPreview(''); return; }
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  function choose(event) {
    const selected = event.target.files?.[0];
    setError(''); setSuccess('');
    if (!selected) return;
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(selected.type) || selected.size > 3 * 1024 * 1024) {
      setError('Wybierz zdjęcie JPG, PNG lub WebP do 3 MB.');
      setFile(null); event.target.value = ''; return;
    }
    setFile(selected);
  }

  async function save(remove = false) {
    if (busy || (!remove && !file)) return;
    setBusy(true); setError(''); setSuccess('');
    try {
      const form = new FormData();
      if (!remove) form.append('avatar', file);
      const data = await api('account/avatar/', remove ? { method: 'DELETE' } : { method: 'PUT', body: form });
      onChanged(data.avatar_url);
      setFile(null);
      if (input.current) input.current.value = '';
      setSuccess(data.detail);
    } catch (error) { setError(error.message); }
    finally { setBusy(false); }
  }

  return <div className="avatar-editor"><div className="avatar-preview"><AccountAvatar url={preview || avatarUrl} name={user.name} large/>{file && <span className="avatar-preview-label">Podgląd nowego zdjęcia</span>}</div>
    <div className="avatar-controls"><label className="avatar-file-label" htmlFor="avatar-file"><Camera size={16}/>Wybierz zdjęcie</label><input id="avatar-file" ref={input} type="file" accept="image/jpeg,image/png,image/webp" disabled={busy} onChange={choose} aria-describedby="avatar-hint"/>
      <p id="avatar-hint" className="password-hint">JPG, PNG lub WebP · maks. 3 MB i 16 megapikseli. Zapisz zdjęcie, aby ustawić je jako awatar.</p>
      <div className="avatar-actions"><button type="button" className="button lime" onClick={() => save()} disabled={!file || busy}>{busy ? <LoaderCircle className="spin" size={16}/> : <Camera size={16}/>}Zapisz awatar</button>{avatarUrl && <button type="button" className="text-link" onClick={() => save(true)} disabled={busy}><Trash2 size={15}/>Usuń zdjęcie</button>}</div>
      {error && <p className="form-error" role="alert">{error}</p>}{success && <p className="form-success" role="status">{success}</p>}
    </div>
  </div>;
}

