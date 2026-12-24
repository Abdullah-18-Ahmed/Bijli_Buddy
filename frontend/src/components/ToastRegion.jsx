import { CircleCheck, X } from 'lucide-react';

export default function ToastRegion({ toast, dismiss }) {
  return <div className="toast-region" role="status" aria-live="polite">
    {toast && <div className="toast">
      <CircleCheck size={20} aria-hidden="true" />
      <span>{toast}</span>
      <button className="icon-button" onClick={dismiss} aria-label="Dismiss message"><X size={16} /></button>
    </div>}
  </div>;
}
