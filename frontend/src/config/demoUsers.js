export const DEMO_USERS = [
  {
    id: "employee_42",
    label: "Engineering (employee_42)",
    shortRole: "Engineering",
    initials: "E4",
    groups: ["group_engineering", "group_backend"],
    avatarClass: "bg-indigo-100 text-indigo-700 border-indigo-200",
  },
  {
    id: "exec_01",
    label: "Executive (exec_01)",
    shortRole: "Executive",
    initials: "EX",
    groups: ["group_engineering", "group_backend", "group_executives"],
    avatarClass: "bg-emerald-100 text-emerald-700 border-emerald-200",
  },
  {
    id: "employee_dave",
    label: "Dave (employee_dave)",
    shortRole: "Individual User",
    initials: "DA",
    groups: [],
    avatarClass: "bg-sky-100 text-sky-700 border-sky-200",
  },
  {
    id: "employee_carol",
    label: "Carol (employee_carol)",
    shortRole: "Individual User",
    initials: "CA",
    groups: [],
    avatarClass: "bg-slate-200 text-slate-700 border-slate-300",
  },
];

export const EXAMPLE_PROMPTS = [
  {
    id: "upload-emp",
    label: "File upload (employee_42)",
    question: "How do I accept an uploaded file in a request?",
    userId: "employee_42",
  },
  {
    id: "phoenix-dave",
    label: "Project Phoenix (Dave)",
    question: "What did Alex send to Bob about Project Phoenix?",
    userId: "employee_dave",
  },
  {
    id: "phoenix-carol",
    label: "Project Phoenix (Carol)",
    question: "What did Alex send to Bob about Project Phoenix?",
    userId: "employee_carol",
  },
  {
    id: "jwt-exec",
    label: "JWT expiry (exec_01)",
    question: "How do I create a JWT access token that expires?",
    userId: "exec_01",
  },
  {
    id: "dc8692-emp",
    label: "DC-8692 approval (employee_42)",
    question: "Who gave the security approval for DC-8692?",
    userId: "employee_42",
  },
];

export function getDemoUser(userId) {
  return DEMO_USERS.find((u) => u.id === userId) || DEMO_USERS[0];
}
