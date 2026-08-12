import type { ReactNode } from 'react';

interface SectionCardProps {
  title: string;
  icon?: ReactNode;
  badge?: ReactNode;
  children: ReactNode;
  className?: string;
  bodyClassName?: string;
}

/**
 * Shared section container — a titled card with a subtle left accent stripe.
 * Keeps the single-screen layout visually consistent.
 */
export default function SectionCard({
  title,
  icon,
  badge,
  children,
  className = '',
  bodyClassName = '',
}: SectionCardProps) {
  return (
    <section
      className={`relative overflow-hidden rounded-lg border border-carbon-700 bg-carbon-900/50 shadow-inset-line ${className}`}
    >
      <div className="absolute left-0 top-0 h-full w-[3px] bg-racing-500/70" />
      <div className="flex items-center justify-between gap-3 border-b border-carbon-700/60 px-4 py-2.5 sm:px-5">
        <div className="flex items-center gap-2.5">
          {icon && <span className="text-racing-500">{icon}</span>}
          <h2 className="font-mono text-[11px] font-semibold tracking-[0.2em] text-carbon-200">
            {title}
          </h2>
        </div>
        {badge}
      </div>
      <div className={`p-4 sm:p-5 ${bodyClassName}`}>{children}</div>
    </section>
  );
}
