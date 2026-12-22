export function Panel({ id, title, action, children, className = "" }) {
  return (
    <section id={id} className={`panel ${className}`}>
      {(title || action) && (
        <header className="panel__header">
          <div>
            {title && <h2 className="panel__title">{title}</h2>}
          </div>
          {action && <div className="panel__action">{action}</div>}
        </header>
      )}
      <div className="panel__body">{children}</div>
    </section>
  );
}
