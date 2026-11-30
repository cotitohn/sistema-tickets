export function StatCard({
  label,
  value,
  tone,
}: {
  label: string;
  value: string;
  tone: "blue" | "cyan" | "amber" | "green" | "violet";
}) {
  const glow: Record<typeof tone, string> = {
    blue: "from-sky-400/30",
    cyan: "from-cyan-300/30",
    amber: "from-amber-300/30",
    green: "from-emerald-300/30",
    violet: "from-violet-300/30",
  };
  return (
    <article className="panel relative overflow-hidden px-5 py-4">
      <div
        className={`pointer-events-none absolute -right-6 -top-8 h-24 w-24 rounded-full bg-gradient-to-br ${glow[tone]} to-transparent`}
      />
      <p className="text-sm text-cyan-50/80">{label}</p>
      <p className="mt-2 text-4xl font-semibold tracking-tight">{value}</p>
    </article>
  );
}
