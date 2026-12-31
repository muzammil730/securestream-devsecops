import http from 'k6/http';
import { sleep } from 'k6';
import { Rate, Trend, Counter } from 'k6/metrics';

const BASE = 'http://nginx:8080';
const VUS = Number(__ENV.TEST_VUS || 50);

const accepted = new Rate('submit_accepted');
const completed = new Rate('job_succeeded');
const submitLatency = new Trend('submit_latency', true);
const completionTime = new Trend('job_completion_time', true);
const pollErrors = new Rate('poll_errors');
const submittedJobs = new Counter('submitted_jobs');
const successfulJobs = new Counter('successful_jobs');

export const options = {
  setupTimeout: '5m',
  scenarios: {
    generation: {
      executor: 'per-vu-iterations',
      vus: VUS,
      iterations: 1,
      maxDuration: '25m',
    },
  },
  thresholds: {
    submit_accepted: ['rate==1'],
    job_succeeded: ['rate==1'],
    iterations: [`count==${VUS}`],
  },
  summaryTrendStats: ['avg', 'min', 'med', 'max', 'p(95)', 'p(99)'],
};

export function setup() {
  const run = Date.now().toString();
  const tokens = [];

  for (let i = 0; i < VUS; i++) {
    const email = `benchmark-${run}-${i}@example.com`;
    const password = `Bench-${run}-${i}!`;

    const body = JSON.stringify({email, password});
    const params = {
      headers: {'Content-Type': 'application/json'},
      tags: {phase: 'setup'},
      timeout: '30s',
    };

    const registration = http.post(
      `${BASE}/api/register`, body, params
    );

    if (registration.status !== 201) {
      throw new Error(`Registration failed: ${registration.status}`);
    }

    const login = http.post(`${BASE}/api/login`, body, params);

    if (login.status !== 200) {
      throw new Error(`Login failed: ${login.status}`);
    }

    const token = login.json('access_token');
    if (!token) throw new Error('Missing login token');

    tokens.push(token);
  }

  console.log(`SETUP | ${VUS} synthetic users ready`);
  return {run, tokens};
}

export default function (data) {
  const index = __VU - 1;
  const headers = {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${data.tokens[index]}`,
    'Idempotency-Key': `benchmark-${data.run}-${index}`,
  };

  const start = Date.now();

  const response = http.post(
    `${BASE}/api/generate`,
    JSON.stringify({
      product_name: 'Benchmark Product',
      description: 'Synthetic performance test',
      simulation_mode: 'success',
    }),
    {headers, tags: {phase: 'submit'}, timeout: '30s'}
  );

  submitLatency.add(response.timings.duration);

  let jobId = null;
  if (response.status === 202) {
    try { jobId = response.json('job_id'); } catch (_) {}
  }

  const ok = response.status === 202 && Boolean(jobId);

  accepted.add(ok);
  console.log(`SUBMIT|${__VU}|${response.status}|${start}|${Date.now()}`);

  if (!ok) {
    completed.add(false);
    return;
  }

  submittedJobs.add(1);

  const deadline = start + 23 * 60 * 1000;

  while (Date.now() < deadline) {
    sleep(5 + Math.random() * 3);

    const result = http.get(`${BASE}/api/jobs/${jobId}`, {
      headers: {'Authorization': headers.Authorization},
      tags: {phase: 'poll', name: '/api/jobs/:id'},
      timeout: '30s',
    });

    pollErrors.add(result.status !== 200);

    if (result.status !== 200) continue;

    const status = result.json('status');

    if (status === 'succeeded' || status === 'failed') {
      const success = status === 'succeeded';
      completed.add(success);

      if (success) {
        successfulJobs.add(1);
        completionTime.add(Date.now() - start);
      }

      console.log(`TERMINAL|${__VU}|${status}|${Date.now()}`);
      return;
    }
  }

  completed.add(false);
  console.log(`TIMEOUT|${__VU}`);
}
