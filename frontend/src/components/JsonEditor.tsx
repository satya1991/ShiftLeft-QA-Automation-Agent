import { useState, useEffect } from "react";

interface Props {
  label: string;
  value: unknown;
  onChange: (val: unknown) => void;
  readOnly?: boolean;
  /** Compact height for review screens that stack many editors */
  compact?: boolean;
}

export default function JsonEditor({
  label,
  value,
  onChange,
  readOnly = false,
  compact = true,
}: Props) {
  const [text, setText] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    setText(JSON.stringify(value, null, 2));
  }, [value]);

  function handleChange(newText: string) {
    setText(newText);
    try {
      const parsed = JSON.parse(newText);
      setError("");
      onChange(parsed);
    } catch {
      setError("Invalid JSON");
    }
  }

  return (
    <div className="json-editor min-w-0 w-full">
      <div className="flex items-center justify-between mb-2 gap-2">
        <label className="text-sm font-medium text-gray-700 truncate">{label}</label>
        {error && (
          <span className="text-xs text-red-500 font-medium shrink-0">{error}</span>
        )}
      </div>
      <textarea
        value={text}
        onChange={(e) => handleChange(e.target.value)}
        readOnly={readOnly}
        rows={compact ? 8 : 14}
        className={`w-full max-w-full p-3 border rounded-lg text-xs font-mono resize-y outline-none transition-colors overflow-auto ${
          compact ? "max-h-48 min-h-[8rem]" : "max-h-80 min-h-[12rem]"
        } ${
          error
            ? "border-red-300 bg-red-50"
            : readOnly
              ? "border-gray-200 bg-gray-50 text-gray-500"
              : "border-gray-300 bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
        }`}
      />
    </div>
  );
}
