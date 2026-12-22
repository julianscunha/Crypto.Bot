import { useId, useLayoutEffect, useRef } from "react";

// <dialog> nativo: foco preso, Esc e retorno de foco vêm de graça.
export function Modal({ title, onCancel, actions, children }) {
  const ref = useRef(null);
  const titleId = useId();

  useLayoutEffect(() => {
    const dialog = ref.current;
    // jsdom não implementa showModal
    if (dialog.showModal) dialog.showModal();
    else dialog.setAttribute("open", "");
    return () => dialog.close?.();
  }, []);

  return (
    <dialog
      ref={ref}
      className="modal"
      aria-labelledby={titleId}
      // Chrome pode fechar no segundo Esc apesar do preventDefault
      onClose={() => { if (!ref.current?.open) onCancel(); }}
      onCancel={(e) => {
        e.preventDefault();
        onCancel();
      }}
    >
      <h2 className="modal__title" id={titleId}>{title}</h2>
      {children}
      <div className="modal__actions">{actions}</div>
    </dialog>
  );
}
