// History (spec 17; PL-M7a): every organisation's December, the player's included: plazas held,
// size band and products, by year. From the API; nothing computed.
import { Stack, Text, Title } from '@mantine/core';
import { useParams } from 'react-router';
import { HistoryTable } from '../components/HistoryTable';
import { LoadError, Loading } from '../core/components/ScreenState';
import { useHistory } from '../lib/api';

export function HistoryScreen() {
  const { slug = '' } = useParams();
  const history = useHistory(slug);
  if (history.isPending) return <Loading />;
  if (!history.data) return <LoadError title="History" error={history.error} />;
  return (
    <Stack gap="md" data-testid="history-screen">
      <Title order={2}>History</Title>
      <Text size="xs" c="dimmed">
        Each organisation as it stood in December.
      </Text>
      <HistoryTable rows={history.data.history} label="History" />
    </Stack>
  );
}
