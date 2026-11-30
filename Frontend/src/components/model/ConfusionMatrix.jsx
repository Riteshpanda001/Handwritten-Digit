import React from 'react';

export default function ConfusionMatrix({ matrix, isLoading }) {
  if (isLoading) {
    return (
      <div className="glass-card" style={{ padding: '2rem', marginBottom: '2rem', textAlign: 'center' }}>
        <p style={{ color: 'var(--text-secondary)' }}>Loading verified model evaluation metrics...</p>
      </div>
    );
  }

  if (!matrix || !Array.isArray(matrix) || matrix.length !== 10) {
    return (
      <div className="glass-card" style={{ padding: '2rem', marginBottom: '2rem', textAlign: 'center' }}>
        <h3 style={{ fontSize: '1.2rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '0.5rem' }}>
          Confusion Matrix Unavailable
        </h3>
        <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
          Live test evaluation metrics are currently unavailable or not yet generated.
        </p>
      </div>
    );
  }

  return (
    <div className="glass-card" style={{ padding: '2rem', marginBottom: '2rem' }}>
      <h3 style={{ fontSize: '1.4rem', fontWeight: 600, marginBottom: '0.5rem', color: 'var(--text-primary)' }}>
        10x10 Multi-Class Confusion Matrix (MNIST Test Split: 10,000 samples)
      </h3>
      <p style={{ fontSize: '0.9rem', color: 'var(--text-secondary)', marginBottom: '1.5rem' }}>
        Actual Digits (Rows) vs. Predicted Digits (Columns). Diagonal cells represent genuine correct classifications evaluated on test data.
      </p>

      <div style={{ overflowX: 'auto' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'center', fontSize: '0.85rem' }}>
          <thead>
            <tr>
              <th style={{ padding: '0.5rem', color: 'var(--text-muted)' }}>True \ Pred</th>
              {Array.from({ length: 10 }, (_, i) => (
                <th key={i} style={{ padding: '0.5rem', color: 'var(--interactive-cyan)', fontWeight: 700 }}>
                  {i}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {matrix.map((row, r) => (
              <tr key={r}>
                <td style={{ padding: '0.5rem', color: 'var(--interactive-cyan)', fontWeight: 700 }}>{r}</td>
                {row.map((val, c) => {
                  const isDiag = r === c;
                  return (
                    <td
                      key={c}
                      style={{
                        padding: '0.6rem',
                        border: '1px solid var(--border-color)',
                        background: isDiag
                          ? 'rgba(34, 211, 238, 0.15)'
                          : val > 0
                          ? 'rgba(239, 68, 68, 0.15)'
                          : 'transparent',
                        color: isDiag ? 'var(--interactive-cyan)' : val > 0 ? '#ef4444' : 'var(--text-muted)',
                        fontWeight: isDiag ? 700 : 400
                      }}
                    >
                      {val}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
