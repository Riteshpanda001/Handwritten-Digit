import React, { useState } from 'react';
import './PredictionActions.css';
import { Copy, Download, RotateCcw, Check } from 'lucide-react';

export default function PredictionActions({ prediction, confidence, extraData, onReset }) {
  const [copied, setCopied] = useState(false);
  const [saved, setSaved] = useState(false);

  const hasResult = prediction !== '?' && prediction !== null && prediction !== undefined;

  const handleCopy = () => {
    if (!hasResult) return;
    const text = `Digit Prediction: ${prediction} (${confidence}% confidence)`;
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleSave = () => {
    if (!hasResult) return;
    try {
      const exportPayload = {
        report: 'Handwritten Digit Inference Result',
        predicted_digit: prediction,
        confidence_percentage: confidence,
        timestamp: new Date().toISOString(),
        analysis: extraData || {}
      };
      const blob = new Blob([JSON.stringify(exportPayload, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `digit_prediction_${prediction}_${Date.now()}.json`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);

      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
    } catch {
      setSaved(false);
    }
  };

  return (
    <div className="prediction-actions-container">
      <button
        className="action-btn"
        onClick={handleCopy}
        disabled={!hasResult}
        title="Copy prediction summary to clipboard"
      >
        {copied ? <Check size={14} color="#10b981" /> : <Copy size={14} />}
        {copied ? 'Copied!' : 'Copy Result'}
      </button>

      <button
        className="action-btn"
        onClick={handleSave}
        disabled={!hasResult}
        title="Export full prediction report as JSON"
      >
        {saved ? <Check size={14} color="#10b981" /> : <Download size={14} />}
        {saved ? 'Exported JSON' : 'Save Result'}
      </button>

      <button className="action-btn" onClick={onReset} title="Reset all state">
        <RotateCcw size={14} /> Reset
      </button>
    </div>
  );
}
