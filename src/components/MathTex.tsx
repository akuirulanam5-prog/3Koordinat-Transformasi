import React, { useMemo } from 'react';
import katex from 'katex';

interface MathTexProps {
  latex: string;
  displayMode?: boolean;
  className?: string;
}

export const MathTex: React.FC<MathTexProps> = ({
  latex,
  displayMode = false,
  className = '',
}) => {
  const html = useMemo(() => {
    try {
      return katex.renderToString(latex, {
        displayMode,
        throwOnError: false,
        strict: false,
        trust: false,
      });
    } catch {
      return latex;
    }
  }, [latex, displayMode]);

  return (
    <span
      className={`katex-wrap ${displayMode ? 'katex-block' : ''} ${className}`}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
};
