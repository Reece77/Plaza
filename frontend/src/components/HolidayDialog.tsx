// PL-M17: Holiday (TST's model): Continue month after month until the chosen month or the first
// interruption, then a summary. Each month is the same month Continue plays (the API's step);
// what stops it, and why, comes from the API.
import { Alert, Button, Checkbox, Group, Modal, Select, Stack, Table, Text } from '@mantine/core';
import { useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef, useState } from 'react';
import { formatMoney } from '../core/lib/format';
import {
  stepHoliday,
  stopHoliday,
  useHoliday,
  useStartHoliday,
  type HolidayStep,
  type HolidaySummary,
} from '../lib/api';

const SEVERITIES = [
  { value: 'minor', label: 'Any event' },
  { value: 'major', label: 'Major and critical events' },
  { value: 'critical', label: 'Critical events only' },
];

function Summary({ summary, reason }: { summary: HolidaySummary; reason: string | null }) {
  const rows: [string, string, string][] = [
    ['Dirty cash', formatMoney(summary.start.dirty_cents), formatMoney(summary.end.dirty_cents)],
    ['Clean cash', formatMoney(summary.start.clean_cents), formatMoney(summary.end.clean_cents)],
    [
      "Last month's sales",
      formatMoney(summary.start.revenue_cents),
      formatMoney(summary.end.revenue_cents),
    ],
    ['Members', String(summary.start.members), String(summary.end.members)],
    ['Heat', summary.start.heat_band, summary.end.heat_band],
  ];
  return (
    <Stack gap="xs" data-testid="holiday-summary">
      {reason && (
        <Alert color="blue" data-testid="holiday-reason">
          {reason}
        </Alert>
      )}
      <Text size="sm">
        While you were away: {summary.months} month{summary.months === 1 ? '' : 's'},{' '}
        {summary.events_answered} event{summary.events_answered === 1 ? '' : 's'} answered for you,{' '}
        {summary.proposals} proposal{summary.proposals === 1 ? '' : 's'}, {summary.hires} hired,{' '}
        {summary.departures} left.
      </Text>
      <Table withTableBorder>
        <Table.Thead>
          <Table.Tr>
            <Table.Th />
            <Table.Th>When you left</Table.Th>
            <Table.Th>Now</Table.Th>
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>
          {rows.map(([label, from, to]) => (
            <Table.Tr key={label}>
              <Table.Td>{label}</Table.Td>
              <Table.Td>{from}</Table.Td>
              <Table.Td>{to}</Table.Td>
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
    </Stack>
  );
}

export function HolidayDialog({
  slug,
  opened,
  onClose,
}: {
  slug: string;
  opened: boolean;
  onClose: () => void;
}) {
  const client = useQueryClient();
  const holiday = useHoliday(slug);
  const start = useStartHoliday(slug);
  const [until, setUntil] = useState<string | null>(null);
  const [severity, setSeverity] = useState<string | null>(null);
  const [approvals, setApprovals] = useState(true);
  const [council, setCouncil] = useState(true);
  const [running, setRunning] = useState(false);
  const [played, setPlayed] = useState<string | null>(null);
  const [last, setLast] = useState<HolidayStep | null>(null);
  const [error, setError] = useState<string | null>(null);
  const live = useRef(true);

  useEffect(() => {
    live.current = true;
    return () => {
      live.current = false;
    };
  }, []);

  const h = holiday.data;
  const chosen = until ?? h?.until_value ?? null;
  const stopOn = severity ?? h?.stop_severity ?? 'major';

  async function run() {
    if (chosen === null) return;
    setError(null);
    setLast(null);
    try {
      await start.mutateAsync({
        until: chosen,
        stop_severity: stopOn as 'minor' | 'major' | 'critical',
        stop_for_approvals: approvals,
        stop_for_council: council,
      });
      setRunning(true);
      for (;;) {
        const step = await stepHoliday(slug);
        if (!live.current) return;
        setPlayed(step.played_label);
        if (!step.go_on) {
          setLast(step);
          break;
        }
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'The holiday stopped');
    } finally {
      setRunning(false);
      void client.invalidateQueries(); // every screen moved on
    }
  }

  return (
    <Modal
      opened={opened}
      onClose={running ? () => undefined : onClose}
      title="Holiday"
      size="lg"
      data-testid="holiday-dialog"
    >
      {h === undefined ? (
        <Text size="sm">Loading…</Text>
      ) : (
        <Stack gap="sm">
          <Text size="sm" c="dimmed">
            Continue month after month while your owners run their areas, until the month you choose
            or the first thing that needs you.
          </Text>
          <Select
            label="Until the end of"
            data={h.months.map((m) => ({ value: m.value, label: m.label }))}
            value={chosen}
            onChange={setUntil}
            allowDeselect={false}
            disabled={running}
            data-testid="holiday-until"
          />
          <Select
            label="Stop for events"
            data={SEVERITIES}
            value={stopOn}
            onChange={setSeverity}
            allowDeselect={false}
            disabled={running}
            data-testid="holiday-severity"
          />
          <Checkbox
            label="Stop when a proposal waits for my approval"
            checked={approvals}
            onChange={(e) => setApprovals(e.currentTarget.checked)}
            disabled={running}
          />
          <Checkbox
            label="Stop for the December council"
            checked={council}
            onChange={(e) => setCouncil(e.currentTarget.checked)}
            disabled={running}
          />
          {error && <Alert color="red">{error}</Alert>}
          {running && <Text data-testid="holiday-progress">Played {played ?? '…'}</Text>}
          {last?.summary && <Summary summary={last.summary} reason={last.reason_text} />}
          <Group justify="flex-end">
            {running ? (
              <Button
                color="orange"
                onClick={() => void stopHoliday(slug)}
                data-testid="holiday-stop"
              >
                Stop
              </Button>
            ) : (
              <>
                <Button variant="default" onClick={onClose}>
                  Close
                </Button>
                <Button onClick={() => void run()} data-testid="holiday-go">
                  Go
                </Button>
              </>
            )}
          </Group>
        </Stack>
      )}
    </Modal>
  );
}
