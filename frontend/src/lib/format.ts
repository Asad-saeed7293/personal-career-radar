const KARACHI_OFFSET_MS = 5 * 60 * 60 * 1000;
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export function formatKarachi(isoUtc: string): string {
  const utcMs = new Date(isoUtc).getTime();
  const karachi = new Date(utcMs + KARACHI_OFFSET_MS);
  const year = karachi.getUTCFullYear();
  const month = MONTHS[karachi.getUTCMonth()];
  const day = karachi.getUTCDate();
  const hours = String(karachi.getUTCHours()).padStart(2, "0");
  const minutes = String(karachi.getUTCMinutes()).padStart(2, "0");
  return `${month} ${day}, ${year}, ${hours}:${minutes} PKT`;
}
