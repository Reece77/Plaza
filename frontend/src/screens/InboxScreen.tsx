// The Inbox (spec 16; PL-M8; PT's InboxScreen ported): this month's events, critical first,
// with their responses as buttons (the A, B and C keys answer the first open one), answered
// events with the response taken, and last month's log lines below. From the API. PL-M17: the
// monthly digest on top, and the area owners' own lines in a table of their own.
import { Alert, Stack, Text, Title } from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useEffect } from 'react';
import { useParams } from 'react-router';
import { DataTable } from '../components/DataTable';
import { DigestCard } from '../components/DigestCard'; // PL-M17
import { EventCard } from '../components/EventCard';
import { LoadError, Loading } from '../core/components/ScreenState';
import { isTypingTarget } from '../hooks/useGameHotkeys';
import { useAnswerEvent, useInbox, type InboxData } from '../lib/api';
import { keyChoice } from '../lib/events';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';

type Line = InboxData['lines'][number];
const helper = createColumnHelper<GameTableFeatures, Line>();
const COLUMNS = helper.columns([helper.accessor('text', { header: 'Last month' })]);
const OWNER_COLUMNS = helper.columns([helper.accessor('text', { header: 'Your owners did' })]);

export function InboxScreen() {
  const { slug = '' } = useParams();
  const inbox = useInbox(slug);
  const answer = useAnswerEvent(slug);
  const first = inbox.data?.events.find((e) => e.status === 'open');
  const firstId = first?.id;

  useEffect(() => {
    const onKey = (ev: KeyboardEvent) => {
      if (firstId === undefined || answer.isPending || isTypingTarget(ev.target)) return;
      if (ev.ctrlKey || ev.metaKey || ev.altKey) return;
      const choice = keyChoice(first, ev.key);
      if (choice === null) return;
      ev.preventDefault();
      answer.mutate({ eventId: firstId, choice });
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [answer, first, firstId]);

  const table = useTable({
    features: gameTableFeatures,
    columns: COLUMNS,
    data: inbox.data?.lines ?? [],
    getRowId: (l) => String(l.id),
  });
  const owners = useTable({
    features: gameTableFeatures,
    columns: OWNER_COLUMNS,
    data: inbox.data?.digest_lines ?? [],
    getRowId: (l) => String(l.id),
  });
  if (inbox.isPending) return <Loading />;
  if (!inbox.data) return <LoadError title="Inbox" error={inbox.error} />;
  const { events } = inbox.data;
  return (
    <Stack gap="md" data-testid="inbox-screen">
      <Title order={2}>Inbox, {inbox.data.date_label}</Title>
      <DigestCard slug={slug} enabled={inbox.data.has_digest === true} />
      {answer.error && <Alert color="red">{answer.error.message}</Alert>}
      {events.length === 0 ? (
        <Text c="dimmed" data-testid="inbox-empty">
          Nothing needs an answer this month.
        </Text>
      ) : (
        events.map((e) => (
          <EventCard
            key={e.id}
            event={e}
            busy={answer.isPending}
            keys={e.id === firstId}
            onAnswer={(choice) => answer.mutate({ eventId: e.id, choice })}
          />
        ))
      )}
      <DataTable table={table} label="Last month" empty="Nothing was reported." />
      {(inbox.data.digest_lines ?? []).length > 0 && (
        <DataTable table={owners} label="Your owners did" />
      )}
    </Stack>
  );
}
