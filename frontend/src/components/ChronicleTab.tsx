// PL-M9d: History's Chronicle tab: the organisation's turning points, by year, read from what is
// already logged (stage reached, storyline endings, the agency's December choices, wars, council
// votes, captures and successions). Months a scenario's builder played are marked. From the API.
import { Badge, Card, Group, Select, Stack, Switch, Text, Title } from '@mantine/core';
import { useState } from 'react';
import { Link } from 'react-router';
import { LoadError, Loading } from '../core/components/ScreenState';
import { byYear, useChronicle, type ChronicleEntry } from '../lib/presentation';

const LINKS: Record<string, string> = { war: 'wars' }; // the war's page

function EntryRow({ slug, e, mark }: { slug: string; e: ChronicleEntry; mark: string }) {
  const to = e.link_kind && e.link_id !== null ? LINKS[e.link_kind] : undefined;
  return (
    <Group gap="xs" wrap="nowrap" align="flex-start" data-testid="chronicle-entry">
      <Text size="xs" c="dimmed" w={70} style={{ flexShrink: 0 }}>
        {e.date_label}
      </Text>
      <Text size="sm" fw={e.major ? 600 : 400}>
        {to ? <Link to={`/game/${slug}/${to}/${e.link_id}`}>{e.headline}</Link> : e.headline}
      </Text>
      {e.before_handover && (
        <Badge size="xs" variant="outline" color="gray" style={{ flexShrink: 0 }}>
          {mark}
        </Badge>
      )}
    </Group>
  );
}

export function ChronicleTab({ slug }: { slug: string }) {
  const [year, setYear] = useState<number | null>(null);
  const [category, setCategory] = useState<string | null>(null);
  const [major, setMajor] = useState(false);
  const chron = useChronicle(slug, { year, category, major });
  if (chron.isPending) return <Loading />;
  if (!chron.data) return <LoadError title="Chronicle" error={chron.error} />;
  const c = chron.data;
  return (
    <Stack gap="md" data-testid="history-chronicle">
      <Group align="flex-end">
        <Select
          label="Year"
          w={120}
          placeholder="Every year"
          data={c.years.map(String)}
          value={year === null ? null : String(year)}
          onChange={(v) => setYear(v === null ? null : Number(v))}
          clearable
        />
        <Select
          label="Kind"
          w={180}
          placeholder="Every kind"
          data={c.categories.map((k) => ({ value: k.key, label: k.label }))}
          value={category}
          onChange={setCategory}
          clearable
        />
        <Switch
          label="Turning points only"
          checked={major}
          onChange={(e) => setMajor(e.currentTarget.checked)}
          data-testid="chronicle-major"
        />
      </Group>
      {c.entries.length === 0 ? (
        <Text c="dimmed">Nothing to tell yet.</Text>
      ) : (
        byYear(c.entries)
          .reverse()
          .map(([y, entries]) => (
            <Card key={y} withBorder padding="sm">
              <Title order={4} mb="xs">
                {y}
              </Title>
              <Stack gap={4}>
                {entries.map((e, i) => (
                  <EntryRow
                    key={`${e.turn}-${i}`}
                    slug={slug}
                    e={e}
                    mark={c.before_handover_label}
                  />
                ))}
              </Stack>
            </Card>
          ))
      )}
    </Stack>
  );
}
