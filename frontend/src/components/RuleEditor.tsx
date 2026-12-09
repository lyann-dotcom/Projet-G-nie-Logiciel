import { useState } from "react";
import type { Rule } from "../types";

interface Props {
  rule: Rule;
  onSave: (code: string, changes: { seuil?: number; actif?: boolean }) => Promise<void>;
}

/** BF6 : activer / désactiver une règle et modifier son seuil. */
export function RuleEditor({ rule, onSave }: Props) {
  const [threshold, setThreshold] = useState(String(rule.seuil));
  const [saving, setSaving] = useState(false);

  const parsed = Number(threshold);
  const valid = Number.isFinite(parsed) && parsed > 0;
  const dirty = valid && parsed !== rule.seuil;

  const run = async (changes: { seuil?: number; actif?: boolean }) => {
    setSaving(true);
    try {
      await onSave(rule.code, changes);
    } finally {
      setSaving(false);
    }
  };

  return (
    <tr className={rule.actif ? "" : "acked"}>
      <td>
        <strong>{rule.code}</strong>
      </td>
      <td>
        {rule.nom}
        <div className="muted small">{rule.description}</div>
      </td>
      <td>
        <input
          className="threshold"
          type="number"
          min="0"
          step="any"
          value={threshold}
          onChange={(e) => setThreshold(e.target.value)}
          aria-label={`Seuil ${rule.code}`}
        />{" "}
        {rule.unite}
      </td>
      <td>
        <label className="switch">
          <input
            type="checkbox"
            checked={rule.actif}
            disabled={saving}
            onChange={(e) => void run({ actif: e.target.checked })}
          />
          {rule.actif ? "Active" : "Désactivée"}
        </label>
      </td>
      <td>
        <button className="btn small" disabled={!dirty || saving} onClick={() => void run({ seuil: parsed })}>
          Enregistrer
        </button>
      </td>
    </tr>
  );
}
