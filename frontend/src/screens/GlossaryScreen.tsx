// PL-M9d: the Glossary (TST M25's pattern): every term the screens use, what it is in the game,
// the screens that show it and related terms, with search. Reachable from the Main menu and in
// game. From the API.
import { Anchor, Badge, Card, Group, Stack, Text, TextInput, Title } from '@mantine/core';
import { useState } from 'react';
import { Link, useParams } from 'react-router';
import { LoadError, Loading } from '../core/components/ScreenState';
import { searchTerms, useGlossary, useHelp } from '../lib/presentation';

export function GlossaryScreen() {
  const { slug } = useParams();
  const glossary = useGlossary();
  const help = useHelp();
  const [query, setQuery] = useState('');
  if (glossary.isPending) return <Loading />;
  if (!glossary.data) return <LoadError title="Glossary" error={glossary.error} />;
  const terms = glossary.data.terms;
  const names = new Map(terms.map((t) => [t.key, t.term]));
  const screens = new Map((help.data?.screens ?? []).map((h) => [h.key, h.title]));
  const shown = searchTerms(terms, query);
  return (
    <Stack
      gap="md"
      maw={760}
      mx={slug ? undefined : 'auto'}
      mt={slug ? 0 : 40}
      data-testid="glossary-screen"
    >
      <Group justify="space-between">
        <Title order={2}>Glossary</Title>
        {!slug && (
          <Anchor component={Link} to="/">
            Main menu
          </Anchor>
        )}
      </Group>
      <TextInput
        placeholder="Search the glossary"
        value={query}
        onChange={(e) => setQuery(e.currentTarget.value)}
        data-testid="glossary-search"
        aria-label="Search the glossary"
      />
      <Text size="xs" c="dimmed">
        {shown.length} of {terms.length} terms
      </Text>
      {shown.map((t) => (
        <Card key={t.key} withBorder padding="sm" id={`term-${t.key}`} data-testid="glossary-term">
          <Text fw={600}>{t.term}</Text>
          <Text size="sm">{t.definition}</Text>
          <Group gap={6} mt={6}>
            {t.screens.map((s) => (
              <Badge key={s} size="xs" variant="outline">
                {screens.get(s) ?? s}
              </Badge>
            ))}
            {t.related.map((r) => (
              <Anchor key={r} size="xs" href={`#term-${r}`} onClick={() => setQuery('')}>
                {names.get(r) ?? r}
              </Anchor>
            ))}
          </Group>
        </Card>
      ))}
    </Stack>
  );
}
