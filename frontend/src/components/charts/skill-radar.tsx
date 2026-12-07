"use client";

import { PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart, ResponsiveContainer } from "recharts";

const LEVEL_SCORE: Record<string, number> = {
  beginner: 1,
  developing: 2,
  competent: 3,
  proficient: 4,
};

export function SkillRadar({ data }: { data: { name: string; level: string }[] }) {
  const chartData = data.map((item) => ({ name: item.name, value: LEVEL_SCORE[item.level] ?? 0 }));
  const summary =
    chartData.length > 0
      ? `Radar chart of self-rated skill levels. ${data
          .map((item) => `${item.name}: ${item.level}`)
          .join(", ")}.`
      : "Radar chart of self-rated skill levels. No skills tracked yet.";

  return (
    <div role="img" aria-label={summary}>
      <ResponsiveContainer width="100%" height={260}>
        <RadarChart data={chartData}>
          <PolarGrid />
          <PolarAngleAxis dataKey="name" fontSize={11} />
          <PolarRadiusAxis angle={30} domain={[0, 4]} tickCount={5} fontSize={10} />
          <Radar dataKey="value" stroke="currentColor" fill="currentColor" fillOpacity={0.3} className="text-primary" />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}
