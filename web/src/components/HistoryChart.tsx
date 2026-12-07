import { useId, useMemo, useState } from 'react';
import type { MouseEvent } from 'react';
import type { HistoryPoint } from '../types';
import { fmt, fmtDate, isFiniteNumber } from '../utils/format';

export type ChartMetric = 'living_standard' | 'gdp' | 'inflation' | 'unemployment';

interface HistoryChartProps {
  data: HistoryPoint[];
  metric: ChartMetric;
  color?: string;
  height?: number;
}

interface PlotPoint {
  x: number;
  y: number;
  value: number;
  point: HistoryPoint;
}

const VIEW_WIDTH = 800;
const PAD = { left: 56, right: 18, top: 18, bottom: 28 };

/** Smooth cubic path that passes exactly through every data point. */
function smoothPath(points: PlotPoint[]): string {
  if (points.length === 0) return '';
  if (points.length === 1) return `M ${points[0].x} ${points[0].y}`;

  let path = `M ${points[0].x} ${points[0].y}`;
  for (let index = 0; index < points.length - 1; index += 1) {
    const current = points[index];
    const next = points[index + 1];
    const midX = (current.x + next.x) / 2;
    path += ` C ${midX} ${current.y}, ${midX} ${next.y}, ${next.x} ${next.y}`;
  }
  return path;
}

export default function HistoryChart({
  data,
  metric,
  color = '#2dd4bf',
  height = 250,
}: HistoryChartProps) {
  const rawId = useId();
  const gradientId = `history-fill-${rawId.replace(/[^a-zA-Z0-9_-]/g, '')}`;
  const [hoverIndex, setHoverIndex] = useState<number | null>(null);

  const plot = useMemo(() => {
    const usable: HistoryPoint[] = data.filter((item) => isFiniteNumber(item[metric]));
    if (usable.length === 0) return null;

    const values = usable.map((item) => item[metric] as number);
    let min = Math.min(...values);
    let max = Math.max(...values);

    if (min === max) {
      min -= 1;
      max += 1;
    }
    const breathingRoom = (max - min) * 0.12;
    min -= breathingRoom;
    max += breathingRoom;
    if (metric === 'living_standard') {
      min = Math.max(0, min);
      max = Math.min(100, max);
      if (max - min < 1) max = Math.min(100, min + 1);
    }

    const plotWidth = VIEW_WIDTH - PAD.left - PAD.right;
    const plotHeight = height - PAD.top - PAD.bottom;
    const points: PlotPoint[] = usable.map((item, index) => ({
      x: PAD.left + (usable.length === 1 ? plotWidth / 2 : (index / (usable.length - 1)) * plotWidth),
      y: PAD.top + (1 - ((item[metric] as number) - min) / (max - min)) * plotHeight,
      value: item[metric] as number,
      point: item,
    }));

    const linePath = smoothPath(points);
    const baseline = PAD.top + plotHeight;
    const areaPath = `${linePath} L ${points[points.length - 1].x} ${baseline} L ${points[0].x} ${baseline} Z`;
    const ticks = [0, 1, 2, 3].map((index) => ({
      y: PAD.top + (plotHeight / 3) * index,
      value: max - ((max - min) / 3) * index,
    }));
    const labelIndices = Array.from(
      new Set([0, Math.floor((usable.length - 1) / 2), usable.length - 1]),
    );

    return { points, linePath, areaPath, ticks, labelIndices, baseline };
  }, [data, metric, height]);

  function handleMouseMove(event: MouseEvent<SVGSVGElement>): void {
    if (!plot || plot.points.length === 0) return;
    const rect = event.currentTarget.getBoundingClientRect();
    if (rect.width === 0) return;
    const svgX = ((event.clientX - rect.left) / rect.width) * VIEW_WIDTH;
    let nearest = 0;
    let bestDistance = Number.POSITIVE_INFINITY;
    plot.points.forEach((point, index) => {
      const distance = Math.abs(point.x - svgX);
      if (distance < bestDistance) {
        bestDistance = distance;
        nearest = index;
      }
    });
    setHoverIndex(nearest);
  }

  if (!plot) {
    return (
      <div className="chart-empty" style={{ height }}>
        <span>No historical data recorded yet. Advance a turn to start the timeline.</span>
      </div>
    );
  }

  const hovered = hoverIndex !== null ? plot.points[hoverIndex] : null;
  const last = plot.points[plot.points.length - 1];

  return (
    <div className="history-chart" style={{ height }}>
      <svg
        viewBox={`0 0 ${VIEW_WIDTH} ${height}`}
        preserveAspectRatio="none"
        onMouseMove={handleMouseMove}
        onMouseLeave={() => setHoverIndex(null)}
        role="img"
        aria-label={`Historical chart of ${metric.replace('_', ' ')} across ${plot.points.length} turns`}
      >
        <defs>
          <linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity="0.32" />
            <stop offset="100%" stopColor={color} stopOpacity="0.01" />
          </linearGradient>
        </defs>

        {plot.ticks.map((tick, index) => (
          <g key={`tick-${index}`}>
            <line
              x1={PAD.left}
              x2={VIEW_WIDTH - PAD.right}
              y1={tick.y}
              y2={tick.y}
              stroke="rgba(148, 174, 204, 0.13)"
              strokeWidth="1"
            />
            <text
              x={PAD.left - 10}
              y={tick.y + 4}
              textAnchor="end"
              className="chart-axis-label"
            >
              {fmt(tick.value, metric === 'gdp' ? 0 : 1)}
            </text>
          </g>
        ))}

        <path d={plot.areaPath} fill={`url(#${gradientId})`} />
        <path
          d={plot.linePath}
          fill="none"
          stroke={color}
          strokeWidth="2.4"
          strokeLinecap="round"
          strokeLinejoin="round"
          vectorEffect="non-scaling-stroke"
        />
        <circle cx={last.x} cy={last.y} r="4.5" fill={color} stroke="#0b1421" strokeWidth="2" />

        {hovered && (
          <g>
            <line
              x1={hovered.x}
              x2={hovered.x}
              y1={PAD.top}
              y2={plot.baseline}
              stroke="rgba(226, 240, 255, 0.35)"
              strokeWidth="1"
              strokeDasharray="4 4"
            />
            <circle cx={hovered.x} cy={hovered.y} r="5" fill="#f8fafc" stroke={color} strokeWidth="2" />
          </g>
        )}

        {plot.labelIndices.map((index) => {
          const point = plot.points[index];
          return (
            <text
              key={`label-${index}`}
              x={point.x}
              y={height - 7}
              textAnchor={index === 0 ? 'start' : index === plot.points.length - 1 ? 'end' : 'middle'}
              className="chart-axis-label chart-axis-label--date"
            >
              {fmtDate(point.point.date)}
            </text>
          );
        })}
      </svg>

      {hovered && (
        <div
          className="chart-tooltip"
          style={{
            left: `${(hovered.x / VIEW_WIDTH) * 100}%`,
            top: `${(hovered.y / height) * 100}%`,
          }}
        >
          <strong>{fmt(hovered.value, metric === 'gdp' ? 0 : 1)}</strong>
          <span>
            Turn {hovered.point.turn} · {fmtDate(hovered.point.date)}
          </span>
        </div>
      )}
    </div>
  );
}
