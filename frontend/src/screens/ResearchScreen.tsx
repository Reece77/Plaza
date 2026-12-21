// The Research screen (PL-M11; ADR PL-0014): six branch columns of nodes, each marked known,
// running, stopped, available or locked; the running projects with their researcher, progress
// in tenths, months left as a range, and cost paid and to pay; and Explain for a node (its
// effect as researched and now, the agency's level against its rating, the caps). Every status,
// range and line comes from the API: true progress and rivals' research never reach here.
import {
  Alert,
  Badge,
  Button,
  Card,
  Drawer,
  Group,
  Progress,
  Select,
  SimpleGrid,
  Stack,
  Text,
  Title,
} from '@mantine/core';
import { useState } from 'react';
import { useParams } from 'react-router';
import { LoadError, Loading } from '../core/components/ScreenState';
import { formatMoney } from '../core/lib/format';
import {
  useResearch,
  useResearchAction,
  useResearchExplain,
  type ResearchActionBody,
  type ResearchBranch,
  type ResearchData,
  type ResearchNode,
  type ResearchProject,
} from '../lib/api';
import { explainValue, monthsLeftLabel, statusColor, statusLabel } from '../lib/research';

type Act = (body: ResearchActionBody) => void;

function NodeCard({
  node,
  act,
  busy,
  onExplain,
}: {
  node: ResearchNode;
  act: Act;
  busy: boolean;
  onExplain: (key: string) => void;
}) {
  const canStart = node.status === 'available' || (node.status === 'stopped' && !node.reason);
  return (
    <Card withBorder padding="xs" data-testid={`node-${node.key}`}>
      <Group justify="space-between" wrap="nowrap" gap={4}>
        <Text size="sm" fw={600}>
          {node.name}
        </Text>
        <Badge
          size="xs"
          color={statusColor(node.status)}
          style={{ flexShrink: 0 }}
          data-testid={`node-status-${node.key}`}
        >
          {statusLabel(node.status)}
        </Badge>
      </Group>
      <Text size="xs">{node.summary}</Text>
      {node.kind === 'research' && (
        <Text size="xs" c="dimmed">
          {formatMoney(node.cost_cents)} over {node.months} months
          {node.status === 'available' &&
            node.requires.length > 0 &&
            ` · after ${node.requires.join(', ')}`}
        </Text>
      )}
      {node.decays_against && (
        <Text size="xs" c="dimmed">
          Fades as the agency&apos;s {node.decays_against} passes level {node.rated_level}
        </Text>
      )}
      {node.status === 'known' &&
        node.effects.map((e) => (
          <Text key={e.key} size="xs" c="teal" data-testid="node-effect">
            {e.label}: {explainValue(e.now_bp, 'bp')} now
          </Text>
        ))}
      {node.reason && node.status !== 'known' && (
        <Text size="xs" c="dimmed" data-testid={`node-reason-${node.key}`}>
          {node.reason}
        </Text>
      )}
      <Group gap={4} mt={4}>
        {canStart && (
          <Button
            size="compact-xs"
            disabled={busy}
            data-testid={`start-${node.key}`}
            onClick={() => act({ kind: 'start_research', node: node.key })}
          >
            {node.status === 'stopped' ? 'Resume' : 'Start'}
          </Button>
        )}
        {node.effects.length > 0 && (
          <Button
            size="compact-xs"
            variant="subtle"
            data-testid={`explain-node-${node.key}`}
            aria-label={`Explain ${node.name}`}
            onClick={() => onExplain(node.key)}
          >
            Explain
          </Button>
        )}
      </Group>
    </Card>
  );
}

function ProjectCard({
  project,
  data,
  act,
  busy,
}: {
  project: ResearchProject;
  data: ResearchData;
  act: Act;
  busy: boolean;
}) {
  const options = [
    { value: '', label: 'No researcher' },
    ...data.members
      .filter((m) => m.researching === null || m.id === project.researcher_id)
      .map((m) => {
        const skill = m.skills.find((s) => s.branch === project.branch);
        const range = skill ? ` (${skill.lo}-${skill.hi})` : '';
        return { value: String(m.id), label: `${m.name}${range}` };
      }),
  ];
  return (
    <Card withBorder padding="sm" data-testid={`project-${project.node}`}>
      <Group justify="space-between">
        <Text fw={600}>{project.name}</Text>
        <Badge color={project.active ? 'blue' : 'gray'}>
          {project.active ? 'Running' : 'Stopped'}
        </Badge>
      </Group>
      <Progress value={project.progress_tenths * 10} mt={4} aria-label="Progress, in tenths" />
      <Text size="xs" mt={4} data-testid="project-months-left">
        {monthsLeftLabel(project.months_left_lo, project.months_left_hi)}
      </Text>
      <Text size="xs" c="dimmed">
        {formatMoney(project.paid_cents)} paid · {formatMoney(project.to_pay_cents)} to pay
      </Text>
      {project.active && (
        <Group mt={4} gap={4} align="end">
          <Select
            size="xs"
            label="Researcher"
            data={options}
            value={project.researcher_id === null ? '' : String(project.researcher_id)}
            allowDeselect={false}
            disabled={busy}
            data-testid={`researcher-${project.branch}`}
            onChange={(v) =>
              act({
                kind: 'assign_researcher',
                branch: project.branch,
                person_id: v === null || v === '' ? null : Number(v),
              })
            }
          />
          <Button
            size="xs"
            variant="default"
            disabled={busy}
            data-testid={`stop-${project.branch}`}
            onClick={() => act({ kind: 'stop_research', branch: project.branch })}
          >
            Stop
          </Button>
        </Group>
      )}
    </Card>
  );
}

function BranchColumn({
  branch,
  act,
  busy,
  onExplain,
}: {
  branch: ResearchBranch;
  act: Act;
  busy: boolean;
  onExplain: (key: string) => void;
}) {
  return (
    <Stack gap={6} data-testid={`branch-${branch.key}`}>
      <Title order={5}>{branch.label}</Title>
      {branch.nodes.map((n) => (
        <NodeCard key={n.key} node={n} act={act} busy={busy} onExplain={onExplain} />
      ))}
    </Stack>
  );
}

function NodeExplain({ slug, node, onClose }: { slug: string; node: string; onClose: () => void }) {
  const explain = useResearchExplain(slug, node);
  return (
    <Drawer opened onClose={onClose} position="right" title={explain.data?.title ?? node}>
      {explain.isPending && <Loading />}
      {explain.isError && <LoadError title="Explain" error={explain.error} />}
      {explain.data && (
        <Stack gap={4} data-testid="research-explain">
          {explain.data.lines.map((l) => (
            <Group key={l.label} justify="space-between" wrap="nowrap">
              <Text size="sm">{l.label}</Text>
              <Text size="sm" className="tst-num" data-testid="research-explain-line">
                {explainValue(l.value, l.unit)}
              </Text>
            </Group>
          ))}
          <Stack gap={2} mt="sm">
            {explain.data.notes.map((n) => (
              <Group key={n.label} justify="space-between" wrap="nowrap">
                <Text size="xs" c="dimmed">
                  {n.label}
                </Text>
                <Text size="xs" c="dimmed" className="tst-num">
                  {explainValue(n.value, n.unit, false)}
                </Text>
              </Group>
            ))}
          </Stack>
        </Stack>
      )}
    </Drawer>
  );
}

export function ResearchScreen() {
  const { slug = '' } = useParams();
  const research = useResearch(slug);
  const action = useResearchAction(slug);
  const [explaining, setExplaining] = useState<string | null>(null);
  if (research.isPending) return <Loading />;
  if (research.isError) return <LoadError title="Research" error={research.error} />;
  const data = research.data;
  const act: Act = (body) => action.mutate(body);
  return (
    <Stack gap="md" data-testid="research-screen">
      <Group justify="space-between">
        <Title order={2}>Research</Title>
        <Text size="sm" c="dimmed" data-testid="research-spent">
          Spent so far: {formatMoney(data.spent_cents)}
        </Text>
      </Group>
      {!data.enabled && <Alert color="gray">Research is switched off in this game.</Alert>}
      {action.isError && (
        <Alert color="red" data-testid="research-refused">
          {action.error.message}
        </Alert>
      )}
      {data.projects.length > 0 && (
        <SimpleGrid cols={{ base: 1, md: 3 }} data-testid="research-projects">
          {data.projects.map((p) => (
            <ProjectCard key={p.node} project={p} data={data} act={act} busy={action.isPending} />
          ))}
        </SimpleGrid>
      )}
      <SimpleGrid cols={{ base: 2, lg: 6 }}>
        {data.branches.map((b) => (
          <BranchColumn
            key={b.key}
            branch={b}
            act={act}
            busy={action.isPending}
            onExplain={setExplaining}
          />
        ))}
      </SimpleGrid>
      {explaining && (
        <NodeExplain slug={slug} node={explaining} onClose={() => setExplaining(null)} />
      )}
    </Stack>
  );
}
