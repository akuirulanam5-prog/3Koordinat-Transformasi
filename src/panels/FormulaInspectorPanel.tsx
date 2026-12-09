import React, { useState } from 'react';
import { BookOpen, ChevronDown, ChevronRight, Sigma } from 'lucide-react';
import { MathTex } from '@/components/MathTex';
import { useAstroStore } from '@/store/useAstroStore';

export const FormulaInspectorPanel: React.FC = () => {
  const result = useAstroStore((s) => s.result);
  const formulaLevel = useAstroStore((s) => s.formulaLevel);
  const setFormulaLevel = useAstroStore((s) => s.setFormulaLevel);

  const [collapsed, setCollapsed] = useState<Record<string, boolean>>({});

  const visibleSteps = result.trace.filter((step) => step.level <= formulaLevel);

  const toggleStep = (id: string) =>
    setCollapsed((prev) => ({ ...prev, [id]: !prev[id] }));

  return (
    <div className="panel-scroll">
      <section className="panel-section">
        <div className="section-header">
          <span className="section-title">
            <Sigma size={13} /> Formula Inspector
          </span>
          <span className="mini-tag mono">Trace Langsung</span>
        </div>

        <div className="segmented-control">
          <button
            type="button"
            className={formulaLevel === 1 ? 'active' : ''}
            onClick={() => setFormulaLevel(1)}
          >
            L1 · Hasil Akhir
          </button>
          <button
            type="button"
            className={formulaLevel === 2 ? 'active' : ''}
            onClick={() => setFormulaLevel(2)}
          >
            L2 · Rumus Utama
          </button>
          <button
            type="button"
            className={formulaLevel === 3 ? 'active' : ''}
            onClick={() => setFormulaLevel(3)}
          >
            L3 · Lengkap
          </button>
        </div>

        <p className="scientific-note" style={{ marginTop: 8 }}>
          Setiap persamaan dan angka substitusi di bawah berasal langsung dari <em>Calculation
          Trace</em> mesin matematis yang sedang aktif (bukan rumus statis). Pengaturan level ini
          juga diterapkan pada ekspor laporan PDF/Markdown.
        </p>
      </section>

      <div className="trace-list">
        {visibleSteps.map((step, index) => {
          const isCollapsed = Boolean(collapsed[step.id]);
          return (
            <article key={step.id} className="trace-step">
              <button
                type="button"
                className="trace-step-header"
                onClick={() => toggleStep(step.id)}
                aria-expanded={!isCollapsed}
              >
                <span className="trace-chevron">
                  {isCollapsed ? <ChevronRight size={13} /> : <ChevronDown size={13} />}
                </span>
                <span className="trace-idx mono">{index + 1}</span>
                <span className="trace-title">{step.title}</span>
                <span className="level-badge mono">L{step.level}</span>
              </button>

              {!isCollapsed && (
                <div className="trace-step-body">
                  <div className="formula-box">
                    <MathTex latex={step.equationLatex} displayMode />
                  </div>

                  {step.substitutionLatex && formulaLevel >= 2 && (
                    <div className="substitution-box">
                      <div className="sub-label">Substitusi Nilai Aktual</div>
                      <MathTex latex={step.substitutionLatex} displayMode />
                    </div>
                  )}

                  {step.variables && formulaLevel >= 2 && (
                    <div className="var-grid">
                      {Object.entries(step.variables).map(([k, v]) => (
                        <div key={k} className="var-row">
                          <span className="var-sym mono">{k}</span>
                          <span className="var-val mono">{v}</span>
                        </div>
                      ))}
                    </div>
                  )}

                  <div className="trace-output-row">
                    <span>Keluaran ({step.unit}):</span>
                    <strong className="mono">{step.outputValue}</strong>
                  </div>

                  <p className="trace-explanation">{step.explanation}</p>

                  {step.sourceReference && (
                    <div className="trace-source">
                      <BookOpen size={11} />
                      <span>Sumber: {step.sourceReference}</span>
                    </div>
                  )}
                </div>
              )}
            </article>
          );
        })}
      </div>

      {formulaLevel === 3 && (
        <section className="panel-section">
          <div className="section-header">
            <span className="section-title">Asumsi & Referensi Algoritma</span>
          </div>
          <ul className="ref-list">
            {result.assumptionsSummary.map((a, i) => (
              <li key={`a-${i}`}>{a}</li>
            ))}
            {result.algorithmReferences.map((r, i) => (
              <li key={`r-${i}`} className="muted">
                {r}
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
};
