// PL-M9d: one time-series chart with its table view (recharts, question 7). One y-axis per chart;
// a legend for two or more series; a crosshair tooltip; thin 2px lines. The categorical order is
// fixed (series keep their slot when others are absent) and was validated against the dark
// surface (#0E1217) with the dataviz skill's validator: every check passes.
import { SegmentedControl, Stack, Table, Text } from '@mantine/core';
import { useState } from 'react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { ChartRow } from '../lib/presentation';

const SERIES_COLOURS = [
  '#338ced',
  '#e76624',
  '#00a888',
  '#d28e05',
  '#e24d8b',
  '#0aac23',
  '#9887ef',
  '#eb6263',
] as const;

const AXIS = '#9BA7B6';
const GRID = '#222B37';
const SURFACE = '#151B23';

export interface Series {
  key: string;
  label: string;
  slot: number; // the series' fixed colour slot
  dashed?: boolean; // a second line of one entity (its colour), told apart by the dash
}

interface Props {
  title: string;
  rows: readonly ChartRow[];
  series: readonly Series[];
  kind?: 'line' | 'stacked' | 'step';
  format?: (value: number) => string;
  ticks?: readonly string[]; // ordinal axis: tick i is named ticks[i]
  testId: string;
}

function show(value: unknown, format: (v: number) => string, ticks?: readonly string[]): string {
  if (typeof value !== 'number') return '';
  if (ticks) return ticks[value] ?? String(value);
  return format(value);
}

export function StatChart({
  title,
  rows,
  series,
  kind = 'line',
  format = (v) => v.toLocaleString('en-US'),
  ticks,
  testId,
}: Props) {
  const [view, setView] = useState('chart');
  const tick = (v: number) => show(v, format, ticks);
  const axisProps = {
    stroke: AXIS,
    tick: { fill: AXIS, fontSize: 11 },
    tickLine: false,
  } as const;
  const y = ticks ? (
    <YAxis
      {...axisProps}
      domain={[-0.3, ticks.length - 0.7]} // padded, so a line on the lowest band clears the axis
      ticks={ticks.map((_t, i) => i)}
      tickFormatter={tick}
      width={70}
      allowDecimals={false}
    />
  ) : (
    <YAxis {...axisProps} tickFormatter={tick} width={80} />
  );
  const common = (
    <>
      <CartesianGrid stroke={GRID} vertical={false} />
      <XAxis dataKey="label" {...axisProps} minTickGap={24} />
      {y}
      <Tooltip
        contentStyle={{ background: SURFACE, border: `1px solid ${GRID}` }}
        labelStyle={{ color: '#E8ECF1' }}
        itemStyle={{ color: '#C9D1DB' }}
        formatter={(v) => show(v, format, ticks)}
      />
      {series.length > 1 && <Legend wrapperStyle={{ color: '#C9D1DB', fontSize: 12 }} />}
    </>
  );
  return (
    <Stack gap="xs" data-testid={testId}>
      <Text fw={600} size="sm">
        {title}
      </Text>
      <SegmentedControl
        size="xs"
        w={160}
        value={view}
        onChange={setView}
        data={[
          { value: 'chart', label: 'Chart' },
          { value: 'table', label: 'Table' },
        ]}
      />
      {view === 'chart' ? (
        <div style={{ width: '100%', height: 240 }}>
          <ResponsiveContainer>
            {kind === 'stacked' ? (
              <AreaChart data={[...rows]}>
                {common}
                {series.map((s) => (
                  <Area
                    key={s.key}
                    dataKey={s.key}
                    name={s.label}
                    stackId="1"
                    type="monotone"
                    stroke={SURFACE}
                    strokeWidth={2}
                    fill={SERIES_COLOURS[s.slot % SERIES_COLOURS.length]}
                    fillOpacity={0.9}
                    isAnimationActive={false}
                  />
                ))}
              </AreaChart>
            ) : (
              <LineChart data={[...rows]}>
                {common}
                {series.map((s) => (
                  <Line
                    key={s.key}
                    dataKey={s.key}
                    name={s.label}
                    type={kind === 'step' ? 'stepAfter' : 'monotone'}
                    stroke={SERIES_COLOURS[s.slot % SERIES_COLOURS.length]}
                    strokeWidth={2}
                    strokeDasharray={s.dashed ? '6 4' : undefined}
                    dot={false}
                    connectNulls={false}
                    isAnimationActive={false}
                  />
                ))}
              </LineChart>
            )}
          </ResponsiveContainer>
        </div>
      ) : (
        <div style={{ maxHeight: 300, overflowY: 'auto' }}>
          <Table striped withTableBorder fz="xs" data-testid={`${testId}-table`}>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Month</Table.Th>
                {series.map((s) => (
                  <Table.Th key={s.key}>{s.label}</Table.Th>
                ))}
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {rows.map((r) => (
                <Table.Tr key={String(r.label)}>
                  <Table.Td>{r.label}</Table.Td>
                  {series.map((s) => (
                    <Table.Td key={s.key}>{show(r[s.key], format, ticks)}</Table.Td>
                  ))}
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </div>
      )}
    </Stack>
  );
}
