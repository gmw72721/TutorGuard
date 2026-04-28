const apiBase = (process.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1").replace(/\/$/, "");
const apiRoot = apiBase.replace(/\/v1$/, "");

async function getJson(path) {
  const response = await fetch(`${apiBase}${path}`);
  if (!response.ok) {
    throw new Error(`${path} returned ${response.status}`);
  }
  return response.json();
}

async function getJsonFromApiRoot(path) {
  const response = await fetch(`${apiRoot}${path}`);
  if (!response.ok) {
    throw new Error(`${apiRoot}${path} returned ${response.status}`);
  }
  return response.json();
}

function assertObject(value, label) {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new Error(`Expected ${label} to return an object`);
  }
}

function assertArray(value, label) {
  if (!Array.isArray(value)) {
    throw new Error(`Expected ${label} to return an array`);
  }
}

function assertField(value, field, label) {
  if (!(field in value)) {
    throw new Error(`Expected ${label} to include '${field}'`);
  }
}

const rootHealth = await getJsonFromApiRoot("/health");
const health = await getJson("/health");
const courses = await getJson("/courses");
const assignments = await getJson("/assignments");
const materials = await getJson("/materials");
const interactions = await getJson("/interactions");
const analytics = await getJson("/analytics/summary");
const modelConfig = await getJson("/model-config");

if (rootHealth.status !== "ok" || health.status !== "ok") {
  throw new Error(
    `Unexpected health response: ${JSON.stringify({ rootHealth, health })}`
  );
}

assertArray(courses, "/courses");
assertArray(assignments, "/assignments");
assertArray(materials, "/materials");
assertArray(interactions, "/interactions");
assertObject(analytics, "/analytics/summary");
assertObject(modelConfig, "/model-config");
assertField(analytics, "total_interactions", "/analytics/summary");
assertField(modelConfig, "tutor_response_provider", "/model-config");

if (courses[0]) {
  assertField(courses[0], "id", "/courses[0]");
  assertField(courses[0], "assignment_count", "/courses[0]");
  const course = await getJson(`/courses/${courses[0].id}`);
  const courseAssignments = await getJson(`/courses/${courses[0].id}/assignments`);
  assertObject(course, `/courses/${courses[0].id}`);
  assertArray(courseAssignments, `/courses/${courses[0].id}/assignments`);
}

if (assignments[0]) {
  assertField(assignments[0], "id", "/assignments[0]");
  assertField(assignments[0], "default_help_level", "/assignments[0]");
  const assignment = await getJson(`/assignments/${assignments[0].id}`);
  const questions = await getJson(`/assignments/${assignments[0].id}/questions`);
  assertObject(assignment, `/assignments/${assignments[0].id}`);
  assertArray(questions, `/assignments/${assignments[0].id}/questions`);

  if (questions[0]) {
    assertField(questions[0], "assignment_id", "/questions[0]");
    assertField(questions[0], "control_policy_json", "/questions[0]");
    const question = await getJson(`/questions/${questions[0].id}`);
    const policy = await getJson(`/questions/${questions[0].id}/policy`);
    assertObject(question, `/questions/${questions[0].id}`);
    assertObject(policy, `/questions/${questions[0].id}/policy`);
    assertArray(policy.controls, `/questions/${questions[0].id}/policy.controls`);
  }
}

console.log(
  [
    "Frontend API check passed:",
    `${courses.length} course(s),`,
    `${assignments.length} assignment(s),`,
    `${materials.length} material(s),`,
    `${interactions.length} interaction(s) fetched from ${apiBase}.`,
  ].join(" ")
);
