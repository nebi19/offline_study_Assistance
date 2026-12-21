// Data several screens need.

import { api } from "../api.js";

export const ROLES = [
  ["admin", "Administrator", "Runs the school setup, staff and settings"],
  ["academic_lead", "Academic lead", "Sees every class; approves question banks"],
  ["teacher", "Teacher", "Works with the classes they teach"],
  ["homeroom", "Homeroom teacher", "Also manages the students of their class"],
  ["lab_coordinator", "Lab coordinator", "Keeps the lab running; prints sign-in cards"],
];
export const roleName = (r) => ROLES.find(([id]) => id === r)?.[1] || r;

export async function currentYear() {
  const { years } = await api("/school/years");
  return years.find((y) => y.is_current) || null;
}

/** Classes of the current year this staff member works with (all for admins). */
export async function myClasses() {
  try {
    return (await api("/school/classes?mine=true")).classes;
  } catch (err) {
    if (err.status === 404) return [];
    throw err;
  }
}

export function remember(key, value) {
  try { value ? sessionStorage.setItem(key, value) : sessionStorage.removeItem(key); } catch { /* */ }
}
export function recall(key) {
  try { return sessionStorage.getItem(key) || ""; } catch { return ""; }
}
