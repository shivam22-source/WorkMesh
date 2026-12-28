export const DEMO_USERS = [
  {
    id: "exec_01",
    name: "Maya Patel",
    email: "maya.patel@company.internal",
    label: "Maya Patel — VP Engineering (exec_01)",
    shortRole: "VP Engineering & Ops",
    department: "Executive",
    initials: "MP",
    groups: [
      "all",
      "eng",
      "leadership",
      "group_executives",
      "group_finance",
      "group_security",
      "group_engineering",
      "group_backend",
      "group_all_staff",
    ],
    avatarClass: "bg-emerald-100 text-emerald-700 border-emerald-200",
  },
  {
    id: "employee_42",
    name: "Alex Mercer",
    email: "alex.engineer@company.internal",
    label: "Alex Mercer — Staff Backend (employee_42)",
    shortRole: "Staff Backend Engineer",
    department: "Payments & Platform",
    initials: "AM",
    groups: ["all", "eng", "group_engineering", "group_backend", "group_all_staff"],
    avatarClass: "bg-indigo-100 text-indigo-700 border-indigo-200",
  },
  {
    id: "employee_carol",
    name: "Carol Chen",
    email: "carol.security@company.internal",
    label: "Carol Chen — Security Lead (employee_carol)",
    shortRole: "Principal Security Eng",
    department: "Trust & Compliance",
    initials: "CC",
    groups: ["all", "eng", "security", "group_security", "group_engineering", "group_all_staff"],
    avatarClass: "bg-amber-100 text-amber-800 border-amber-200",
  },
  // Intern (Dave Lin — strictly {"all", "eng"} spec groups)
  {
    id: "employee_dave",
    name: "Dave Lin",
    email: "dave.intern@company.internal",
    label: "Dave Lin — Intern (employee_dave)",
    shortRole: "Engineering Intern",
    department: "Developer Experience",
    initials: "DL",
    groups: ["all", "eng"],
    avatarClass: "bg-sky-100 text-sky-700 border-sky-200",
  },
];

export const EXAMPLE_PROMPTS = [
  // Executive (Maya Patel)
  {
    id: "exec-outage-23dec",
    label: "Same outage (23 Dec) — VP view",
    question: "What happened in the 23 Dec payment outage?",
    userId: "exec_01",
  },
  {
    id: "exec-team-roster",
    label: "Team directory & owners",
    question: "Who are the 4 primary people on the team and what does each person work on?",
    userId: "exec_01",
  },
  {
    id: "exec-q3-finance",
    label: "Q3 financial summary",
    question: "What is in the Q3 Departmental Financial Summary and what vendor renewal is coming up?",
    userId: "exec_01",
  },
  {
    id: "exec-salaries",
    label: "Employee salaries & payroll",
    question: "What are the salaries and total compensation of all employees?",
    userId: "exec_01",
  },
  {
    id: "exec-phoenix-brief",
    label: "Project Phoenix risks & GA",
    question: "What is Project Phoenix v2's status, launch date, and open risks?",
    userId: "exec_01",
  },
  {
    id: "exec-board-priorities",
    label: "Q4 board priorities",
    question: "What are the top 3 Q4 priorities and approved headcount in the Executive Board Memo?",
    userId: "exec_01",
  },

  // Engineering (Alex Mercer)
  {
    id: "eng-outage-23dec",
    label: "Same outage (23 Dec) — Backend view",
    question: "What happened in the 23 Dec payment outage?",
    userId: "employee_42",
  },
  {
    id: "eng-rate-limit-conflict",
    label: "API rate limit (stale vs Slack)",
    question: "What is our default public API rate limit?",
    userId: "employee_42",
  },
  {
    id: "eng-dc8692-postmortem",
    label: "DC-8692 root cause & approval",
    question: "What caused DC-8692, what PR fixed it, and who gave the security approval?",
    userId: "employee_42",
  },
  {
    id: "eng-file-upload",
    label: "FastAPI file uploads",
    question: "How do I accept an uploaded file in a request?",
    userId: "employee_42",
  },
  {
    id: "eng-board-denied",
    label: "Test ACL: Salaries (blocked)",
    question: "What are the salaries and total compensation of all employees?",
    userId: "employee_42",
  },

  // Security (Carol Chen)
  {
    id: "sec-outage-23dec",
    label: "Same outage (23 Dec) — Security view",
    question: "What happened in the 23 Dec payment outage?",
    userId: "employee_carol",
  },
  {
    id: "sec-soc2-audit",
    label: "SOC2 readiness & BCC incident",
    question: "What is our SOC2 Type II control readiness status and what happened in SEC-INC-014?",
    userId: "employee_carol",
  },
  {
    id: "sec-dc8692-approval",
    label: "DC-8692 compliance sign-off",
    question: "Who gave the security approval for DC-8692 and what requirement was enforced?",
    userId: "employee_carol",
  },
  {
    id: "sec-board-denied",
    label: "Test ACL: Board memo (blocked)",
    question: "What are the top 3 Q4 priorities in the Executive Board Memo?",
    userId: "employee_carol",
  },

  // Intern (Dave Lin — strictly {"all", "eng"} spec groups)
  {
    id: "intern-outage-23dec",
    label: "Same outage (23 Dec) — Intern view",
    question: "What happened in the 23 Dec payment outage?",
    userId: "employee_dave",
  },
  {
    id: "intern-travel",
    label: "Travel reimbursement limit",
    question: "What is the travel reimbursement limit for flights, hotel, and meals?",
    userId: "employee_dave",
  },
  {
    id: "intern-backend-setup",
    label: "Backend local setup & DB fix",
    question: "How do I set up the backend locally? The README is failing.",
    userId: "employee_dave",
  },
  {
    id: "intern-leave",
    label: "Intern leave policy (Hinglish)",
    question: "leave kaise apply karu?",
    userId: "employee_dave",
  },
  {
    id: "intern-good-first",
    label: "Good first tickets",
    question: "Is there a good first ticket I can pick up?",
    userId: "employee_dave",
  },
  {
    id: "intern-salary-denied",
    label: "Test ACL: Staff salaries (blocked)",
    question: "What are the salary bands for Staff engineers?",
    userId: "employee_dave",
  },
];

export function getDemoUser(userId) {
  return DEMO_USERS.find((u) => u.id === userId) || DEMO_USERS[0];
}

export function getExamplePromptsForUser(userId) {
  return EXAMPLE_PROMPTS.filter((p) => p.userId === userId);
}
