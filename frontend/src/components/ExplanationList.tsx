interface ExplanationListProps {
  reasons: string[];
}

function tagOf(reason: string): { tag: string | null; body: string } {
  const match = reason.match(/^\[([^\]]+)\]\s*(.*)$/);
  if (match) return { tag: match[1], body: match[2] };
  return { tag: null, body: reason };
}

const TAG_COLORS: Record<string, string> = {
  Heuristic: "text-accent-cyan border-accent-cyan/30 bg-accent-cyan/10",
  Face: "text-warn border-warn/30 bg-warn/10",
  Graphic: "text-human border-human/30 bg-human/10",
};

export function ExplanationList({ reasons }: ExplanationListProps) {
  return (
    <div className="panel p-4">
      <h3 className="label-caps mb-4">Explanation</h3>
      <ul className="space-y-2.5">
        {reasons.map((reason, idx) => {
          const { tag, body } = tagOf(reason);
          const isHfTag = tag?.startsWith("HF model");
          const chipClass = isHfTag
            ? "text-accent border-accent/30 bg-accent/10"
            : TAG_COLORS[tag ?? ""] ?? "text-slate-400 border-border bg-bg-elevated";
          return (
            <li key={idx} className="flex items-start gap-2.5 text-sm text-slate-300 leading-relaxed">
              <span className="mt-1.5 w-1 h-1 rounded-full bg-accent shrink-0" />
              <span>
                {tag && (
                  <span className={`inline-block mr-1.5 px-1.5 py-0.5 rounded text-[10px] font-mono font-medium border align-middle ${chipClass}`}>
                    {isHfTag ? "HF" : tag}
                  </span>
                )}
                {body}
              </span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
