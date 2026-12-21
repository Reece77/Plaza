import {
  Alert,
  Button,
  NumberInput,
  Progress,
  Select,
  Stack,
  Switch,
  Text,
  TextInput,
  Title,
} from '@mantine/core';
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router';
import { toSaveSlug } from '../core/lib/slug';
import { useMeta, useNewGame } from '../lib/api';
import { jobLabel, useJob, useStartGame, useStarts } from '../lib/presentation';

const STANDARD = 'standard'; // PL-M9d: the start picker's January 2006 campaign

// PL-M18: the persona lean and the family setting (the API's own keys).
type Lean = '' | 'feared' | 'respected' | 'reckless' | 'discreet';
type FamilySetting = 'none' | 'partner' | 'partner_children';
const LEANS: { value: Lean; label: string }[] = [
  { value: '', label: 'No lean' },
  { value: 'feared', label: 'Feared' },
  { value: 'respected', label: 'Respected' },
  { value: 'reckless', label: 'Reckless' },
  { value: 'discreet', label: 'Discreet' },
];
const FAMILIES: { value: FamilySetting; label: string }[] = [
  { value: 'none', label: 'None' },
  { value: 'partner', label: 'A partner' },
  { value: 'partner_children', label: 'A partner and children' },
];
const asLean = (v: string | null): Lean => LEANS.find((x) => x.value === v)?.value ?? '';
const asFamily = (v: string | null): FamilySetting =>
  FAMILIES.find((x) => x.value === v)?.value ?? 'none';

export function NewGameScreen() {
  const meta = useMeta();
  const create = useNewGame();
  const navigate = useNavigate();
  const [orgName, setOrgName] = useState('');
  const [leaderName, setLeaderName] = useState('');
  const [background, setBackground] = useState<string | null>(null);
  const [difficulty, setDifficulty] = useState<string | null>(null);
  const [ironman, setIronman] = useState(false);
  const [leaderAge, setLeaderAge] = useState<number | null>(null);
  const [persona, setPersona] = useState<Lean>(''); // PL-M18
  const [family, setFamily] = useState<FamilySetting>('none'); // PL-M18
  const chosenAge = leaderAge ?? meta.data?.leader_age_default ?? null;
  const chosenDifficulty = difficulty ?? meta.data?.default_difficulty ?? null;
  const chosenBackground = background ?? meta.data?.backgrounds[0]?.id ?? null;
  const lean = meta.data?.backgrounds.find((b) => b.id === chosenBackground)?.description;
  const starts = useStarts(); // PL-M9d: scenario starts and the guide's default
  const build = useStartGame();
  const [scenario, setScenario] = useState(STANDARD);
  const [guide, setGuide] = useState<boolean | null>(null);
  const [jobId, setJobId] = useState<number | null>(null);
  const job = useJob(jobId);
  const guideOn = guide ?? starts.data?.guide_default ?? false;
  const picked = starts.data?.starts.find((s) => s.id === scenario);
  const building = jobId !== null && job.data?.status !== 'failed';
  const ready =
    orgName.trim() !== '' && leaderName.trim() !== '' && chosenBackground !== null && !building;
  useEffect(() => {
    if (job.data?.status === 'done') void navigate(`/game/${job.data.slug}`);
  }, [job.data, navigate]);

  const start = () => {
    const body = {
      slug: toSaveSlug(orgName) || 'organisation',
      org_name: orgName.trim(),
      leader_name: leaderName.trim(),
      background: chosenBackground ?? '',
      difficulty: chosenDifficulty ?? undefined,
      ironman,
      leader_age: chosenAge ?? undefined,
      guide: guideOn,
    };
    if (scenario === STANDARD) {
      create.mutate(
        { ...body, lean: persona, family },
        { onSuccess: (state) => navigate(`/game/${state.slug}`) },
      );
    } else {
      build.mutate({ ...body, start: scenario }, { onSuccess: (j) => setJobId(j.id) });
    }
  };

  return (
    <Stack maw={480} mx="auto" mt={80} gap="md">
      <Title order={2}>New game</Title>
      <TextInput
        label="Organisation name"
        value={orgName}
        onChange={(e) => setOrgName(e.currentTarget.value)}
      />
      <TextInput
        label="Leader name"
        value={leaderName}
        onChange={(e) => setLeaderName(e.currentTarget.value)}
      />
      <NumberInput
        label="Leader age"
        min={meta.data?.leader_age_min}
        max={meta.data?.leader_age_max}
        value={chosenAge ?? ''}
        onChange={(v) => setLeaderAge(typeof v === 'number' ? v : null)}
        clampBehavior="strict"
      />
      <Select
        label="Background"
        data={(meta.data?.backgrounds ?? []).map((b) => ({ value: b.id, label: b.name }))}
        value={chosenBackground}
        onChange={setBackground}
        allowDeselect={false}
      />
      {lean && (
        <Text size="sm" c="dimmed" data-testid="background-lean">
          {lean}
        </Text>
      )}
      <Select
        label="Persona lean"
        description="The public trait the leader starts known for"
        data={LEANS}
        value={persona}
        onChange={(v) => setPersona(asLean(v))}
        allowDeselect={false}
        data-testid="lean-picker"
      />
      <Select
        label="Family"
        description="Relationships and pressure points, reported only as outcomes"
        data={FAMILIES}
        value={family}
        onChange={(v) => setFamily(asFamily(v))}
        allowDeselect={false}
        data-testid="family-picker"
      />
      <Select
        label="Difficulty"
        data={(meta.data?.difficulties ?? []).map((d) => ({ value: d.id, label: d.name }))}
        value={chosenDifficulty}
        onChange={setDifficulty}
        allowDeselect={false}
      />
      <Select
        label="Start"
        data={[
          { value: STANDARD, label: starts.data?.standard ?? 'Standard campaign' },
          ...(starts.data?.starts ?? []).map((s) => ({ value: s.id, label: s.name })),
        ]}
        value={scenario}
        onChange={(v) => v && setScenario(v)}
        allowDeselect={false}
        data-testid="start-picker"
      />
      {picked && (
        <Text size="sm" c="dimmed" data-testid="start-description">
          {picked.description} The years before {picked.date_label} are played for you when the game
          is built, which takes a minute or two.
        </Text>
      )}
      <Switch
        label="Guide me through the first year"
        checked={guideOn}
        onChange={(e) => setGuide(e.currentTarget.checked)}
        data-testid="guide-switch"
      />
      <Switch
        label="Ironman (one save; capture or death is final)"
        checked={ironman}
        onChange={(e) => setIronman(e.currentTarget.checked)}
      />
      {create.error && <Alert color="warn">{create.error.message}</Alert>}
      {build.error && <Alert color="warn">{build.error.message}</Alert>}
      {job.data && (
        <Stack gap={4} data-testid="build-progress">
          <Text size="sm">{jobLabel(job.data)}</Text>
          {job.data.status === 'running' && (
            <Progress value={(job.data.month / Math.max(job.data.months, 1)) * 100} />
          )}
        </Stack>
      )}
      <Button
        onClick={start}
        loading={create.isPending || build.isPending || building}
        disabled={!ready}
      >
        Break away
      </Button>
    </Stack>
  );
}
