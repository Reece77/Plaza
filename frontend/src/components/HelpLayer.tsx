// PL-M9d: help for every screen. The `?` key (not while typing) and the Help buttons open a
// drawer with the screen's help entry: what it shows, what can be decided there and its
// glossary terms; in a game, the guided first year can be replayed from here. Outside a game a
// Help button sits at the top right. The achievement toast lives here too, on every screen.
import { Anchor, Badge, Button, Drawer, Group, Notification, Stack, Text } from '@mantine/core';
import { useEffect } from 'react';
import { Link, useLocation } from 'react-router';
import { isTypingTarget } from '../hooks/useGameHotkeys';
import {
  closeHelp,
  dismissToast,
  gameSlug,
  helpFor,
  openHelp,
  toggleHelp,
  useGlossary,
  useHelp,
  useHelpOpen,
  usePutGuide,
  useToasts,
} from '../lib/presentation';

const TOAST_MS = 8000;

function Toasts() {
  const toasts = useToasts();
  const first = toasts[0]?.key;
  useEffect(() => {
    if (first === undefined) return;
    const timer = window.setTimeout(() => dismissToast(first), TOAST_MS);
    return () => window.clearTimeout(timer);
  }, [first]);
  if (toasts.length === 0) return null;
  return (
    <Stack
      gap="xs"
      style={{
        position: 'fixed',
        bottom: 16,
        right: 16,
        zIndex: 400,
        width: 320,
        pointerEvents: 'none', // never in the way of a click; only the close button takes one
      }}
    >
      {toasts.map((t) => (
        <Notification
          key={t.key}
          title="Achievement earned"
          onClose={() => dismissToast(t.key)}
          styles={{ closeButton: { pointerEvents: 'auto' } }}
          data-testid="achievement-toast"
        >
          {t.title}
        </Notification>
      ))}
    </Stack>
  );
}

function Replay({ slug }: { slug: string }) {
  const put = usePutGuide(slug);
  return (
    <Button
      size="xs"
      variant="default"
      onClick={() => put.mutate({ restart: true }, { onSuccess: closeHelp })}
      loading={put.isPending}
      data-testid="guide-replay"
    >
      Replay the guided first year
    </Button>
  );
}

export function HelpLayer() {
  const { pathname } = useLocation();
  const open = useHelpOpen();
  const help = useHelp();
  const glossary = useGlossary();
  const entry = helpFor(pathname, help.data?.screens ?? []);
  const slug = gameSlug(pathname);
  const names = new Map((glossary.data?.terms ?? []).map((t) => [t.key, t.term]));
  const glossaryPath = slug ? `/game/${slug}/glossary` : '/glossary';

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.key !== '?' || event.ctrlKey || event.metaKey || event.altKey) return;
      if (isTypingTarget(event.target)) return;
      event.preventDefault();
      toggleHelp();
    }
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);
  useEffect(() => closeHelp(), [pathname]);

  return (
    <>
      {slug === null && (
        <Button
          size="xs"
          variant="subtle"
          onClick={openHelp}
          style={{ position: 'fixed', top: 12, right: 16, zIndex: 300 }}
          data-testid="help-button"
        >
          Help
        </Button>
      )}
      <Drawer
        opened={open}
        onClose={closeHelp}
        position="right"
        size="md"
        title={
          // The drawer's title is already a heading (h2), so this only sets how it looks.
          <Text span fz="h3" lh="h3" fw={700}>
            {entry ? entry.title : 'Help'}
          </Text>
        }
        data-testid="help-drawer"
      >
        {entry ? (
          <Stack gap="md" data-testid={`help-entry-${entry.key}`}>
            <Stack gap={2}>
              <Text fw={600} size="sm">
                What it shows
              </Text>
              <Text size="sm">{entry.shows}</Text>
            </Stack>
            <Stack gap={2}>
              <Text fw={600} size="sm">
                What you decide here
              </Text>
              <Text size="sm">{entry.decide}</Text>
            </Stack>
            {entry.terms.length > 0 && (
              <Group gap={6}>
                {entry.terms.map((t) => (
                  <Badge
                    key={t}
                    variant="outline"
                    component={Link}
                    to={`${glossaryPath}#term-${t}`}
                    onClick={closeHelp}
                    style={{ cursor: 'pointer' }}
                  >
                    {names.get(t) ?? t}
                  </Badge>
                ))}
              </Group>
            )}
          </Stack>
        ) : (
          <Text size="sm" c="dimmed">
            No help for this screen.
          </Text>
        )}
        <Stack gap="xs" mt="xl">
          <Anchor component={Link} to={glossaryPath} onClick={closeHelp} size="sm">
            Open the glossary
          </Anchor>
          {slug !== null && <Replay slug={slug} />}
          <Text size="xs" c="dimmed">
            Press ? on any screen to open or close this panel.
          </Text>
        </Stack>
      </Drawer>
      <Toasts />
    </>
  );
}
