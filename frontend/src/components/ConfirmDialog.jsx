import { useEffect, useId, useRef } from 'react';

export default function ConfirmDialog({ open, title, children, onCancel, onConfirm,
  confirmLabel = 'Confirm', busy = false }) {
  const ref = useRef(null);
  const heading = useId();

  useEffect(() => {
    const dialog = ref.current;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  return <dialog ref={ref} aria-labelledby={heading} onCancel={(event) => {
    event.preventDefault();
    if (!busy) onCancel();
  }}>
    <h2 id={heading}>{title}</h2>
    {children}
    <div className="actions dialog-actions">
      <button type="button" className="button secondary" disabled={busy} onClick={onCancel} autoFocus>Cancel</button>
      <button type="button" className="button primary" disabled={busy} onClick={onConfirm}>{confirmLabel}</button>
    </div>
  </dialog>;
}
