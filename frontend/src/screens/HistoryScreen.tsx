// History (spec 17; PL-M7a): every organisation's December, the player's included: plazas held,
// size band and products, by year. PL-M8 adds two tabs: Events (each year's events with the
// response taken, and the storylines) and Reports (year-end reports and council minutes).
// PL-M9d puts the Chronicle (the organisation's turning points) first.
// From the API; nothing computed.
import { Card, Select, Stack, Tabs, Text, Title } from '@mantine/core';
import { useState } from 'react';
import { useParams } from 'react-router';
import { ChronicleTab } from '../components/ChronicleTab';
import { EventCard } from '../components/EventCard';
import { HistoryTable } from '../components/HistoryTable';
import { LoadError, Loading } from '../core/components/ScreenState';
import {
  useEventHistory,
  useHistory,
  useStorylines,
  useTexts,
  type TextItem,
  type TextKindName,
} from '../lib/api';

function December({ slug }: { slug: string }) {
  const history = useHistory(slug);
  if (history.isPending) return <Loading />;
  if (!history.data) return <LoadError title="History" error={history.error} />;
  return (
    <Stack gap="md">
      <Text size="xs" c="dimmed">
        Each organisation as it stood in December.
      </Text>
      <HistoryTable rows={history.data.history} label="History" />
    </Stack>
  );
}

function Events({ slug }: { slug: string }) {
  const [year, setYear] = useState<number | null>(null);
  const history = useEventHistory(slug, year);
  const stories = useStorylines(slug);
  if (history.isPending) return <Loading />;
  if (!history.data) return <LoadError title="Events" error={history.error} />;
  const { years, events } = history.data;
  return (
    <Stack gap="md" data-testid="history-events">
      <Select
        label="Year"
        w={140}
        data={years.map(String)}
        value={String(history.data.year)}
        onChange={(v) => setYear(v === null ? null : Number(v))}
        allowDeselect={false}
      />
      {events.length === 0 ? (
        <Text c="dimmed">No events that year.</Text>
      ) : (
        events.map((e) => <EventCard key={e.id} event={e} />)
      )}
      <Title order={4}>Storylines</Title>
      {(stories.data?.storylines ?? []).length === 0 ? (
        <Text c="dimmed">No storyline has begun.</Text>
      ) : (
        stories.data?.storylines.map((s) => (
          <Card key={s.id} withBorder padding="xs" data-testid={`storyline-${s.id}`}>
            <Text fw={600}>{s.title}</Text>
            <Text size="sm">{s.summary}</Text>
            <Text size="xs" c="dimmed">
              {s.started_label} to {s.ended_label ?? 'now'} ({s.status})
            </Text>
          </Card>
        ))
      )}
    </Stack>
  );
}

const REPORT_KINDS: { value: TextKindName; label: string }[] = [
  { value: 'year_end_report', label: 'Year-end reports' },
  { value: 'council_minutes', label: 'Council minutes' },
  { value: 'field_report', label: 'Field reports' },
  { value: 'tip', label: 'Tips' },
  { value: 'monthly_digest', label: 'Monthly digests' }, // PL-M17
  { value: 'sitdown_report', label: 'Sit-downs' }, // PL-M15
];

function Report({ text }: { text: TextItem }) {
  return (
    <Card withBorder padding="sm" data-testid={`text-${text.id}`}>
      <Text fw={600}>{text.title}</Text>
      <Text size="xs" c="dimmed">
        {text.date_label}
      </Text>
      <Text size="sm" style={{ whiteSpace: 'pre-wrap' }}>
        {text.body}
      </Text>
    </Card>
  );
}

function Reports({ slug }: { slug: string }) {
  const [kind, setKind] = useState<TextKindName>('year_end_report');
  const texts = useTexts(slug, kind);
  return (
    <Stack gap="md" data-testid="history-reports">
      <Select
        label="Kind"
        w={220}
        data={REPORT_KINDS}
        value={kind}
        onChange={(v) => v && setKind(v as TextKindName)}
        allowDeselect={false}
      />
      {texts.isPending ? (
        <Loading />
      ) : !texts.data ? (
        <LoadError title="Reports" error={texts.error} />
      ) : texts.data.texts.length === 0 ? (
        <Text c="dimmed">Nothing written yet.</Text>
      ) : (
        texts.data.texts.map((t) => <Report key={t.id} text={t} />)
      )}
    </Stack>
  );
}

export function HistoryScreen() {
  const { slug = '' } = useParams();
  return (
    <Stack gap="md" data-testid="history-screen">
      <Title order={2}>History</Title>
      <Tabs defaultValue="chronicle" keepMounted={false}>
        <Tabs.List>
          <Tabs.Tab value="chronicle">Chronicle</Tabs.Tab>
          <Tabs.Tab value="december">December</Tabs.Tab>
          <Tabs.Tab value="events">Events</Tabs.Tab>
          <Tabs.Tab value="reports">Reports</Tabs.Tab>
        </Tabs.List>
        <Tabs.Panel value="chronicle" pt="md">
          <ChronicleTab slug={slug} />
        </Tabs.Panel>
        <Tabs.Panel value="december" pt="md">
          <December slug={slug} />
        </Tabs.Panel>
        <Tabs.Panel value="events" pt="md">
          <Events slug={slug} />
        </Tabs.Panel>
        <Tabs.Panel value="reports" pt="md">
          <Reports slug={slug} />
        </Tabs.Panel>
      </Tabs>
    </Stack>
  );
}
