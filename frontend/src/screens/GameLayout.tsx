import { Alert, AppShell, Button, Group, NavLink, Text } from '@mantine/core';
import { useCallback, useState } from 'react';
import { Link, Outlet, useNavigate, useParams } from 'react-router';
import { CommandPalette } from '../components/CommandPalette';
import { ScreenErrorBoundary } from '../core/components/ScreenErrorBoundary';
import { useGameHotkeys } from '../hooks/useGameHotkeys';
import { useAdvance, useGameState } from '../lib/api';
import { inboxLabel } from '../lib/events';
import { SCREENS } from '../lib/nav';
import { usePaletteHotkey } from '../lib/palette';

export function GameLayout() {
  const { slug = '' } = useParams();
  const navigate = useNavigate();
  const game = useGameState(slug);
  const advance = useAdvance(slug);
  const [palette, setPalette] = useState(false);
  const ended = game.data !== undefined && game.data.status !== 'active';
  const critical = game.data?.critical_event_id ?? null; // PL-M8: Continue waits on it
  const canContinue = !!game.data && !ended && !advance.isPending && critical === null;

  const onContinue = useCallback(() => {
    if (canContinue) advance.mutate();
  }, [advance, canContinue]);
  useGameHotkeys(onContinue, (index) => {
    const screen = SCREENS[index];
    if (screen) void navigate(`/game/${slug}/${screen.path}`);
  });
  usePaletteHotkey(useCallback(() => setPalette(true), []));

  return (
    <AppShell header={{ height: 52 }} navbar={{ width: 200, breakpoint: 'sm' }} padding="md">
      <AppShell.Header>
        <Group h="100%" px="md" justify="space-between">
          <Text fw={600}>{game.data?.org_name ?? 'Plaza'}</Text>
          <Group>
            <Text data-testid="date">
              {ended ? game.data?.last_date_label : (game.data?.date_label ?? '')}
            </Text>
            <Button
              onClick={onContinue}
              loading={advance.isPending}
              disabled={!canContinue}
              title={critical !== null ? 'Answer the critical event first' : undefined}
              data-testid="continue"
            >
              {ended ? 'Campaign complete' : 'Continue'}
            </Button>
          </Group>
        </Group>
      </AppShell.Header>
      <AppShell.Navbar p="xs" style={{ overflowY: 'auto' }}>
        {SCREENS.map((s) => (
          <NavLink
            key={s.path}
            component={Link}
            to={`/game/${slug}/${s.path}`}
            label={s.path === 'inbox' ? inboxLabel(s.label, game.data?.inbox_unread) : s.label}
          />
        ))}
        <NavLink component={Link} to="/saves" label="Saves" />
        <NavLink component={Link} to="/" label="Main menu" />
      </AppShell.Navbar>
      <AppShell.Main>
        {game.data?.standing === 'holder' && (
          <Alert color="orange" mb="md" data-testid="standing-holder">
            You were deposed and play on as a plaza holder: you act only on your home plaza, its
            units and your own recruiting, and you vote on the council. Other actions are refused.
          </Alert>
        )}
        {critical !== null && (
          <Alert color="red" mb="md" data-testid="critical-banner">
            A critical event waits for your answer: Continue is refused until it is answered.{' '}
            <Link to={`/game/${slug}/inbox`}>Open the Inbox</Link>
          </Alert>
        )}
        {advance.error && (
          <Alert color="red" mb="md">
            {advance.error.message}
          </Alert>
        )}
        <ScreenErrorBoundary>
          <Outlet />
        </ScreenErrorBoundary>
      </AppShell.Main>
      <CommandPalette saveId={slug} opened={palette} onClose={() => setPalette(false)} />
    </AppShell>
  );
}
