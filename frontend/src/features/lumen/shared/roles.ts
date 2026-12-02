// Sender and receiver look the same on every Lumen screen: sender = brand orange, receiver = blue.
// Fact ids carry the role too: S.. = sender, R.. = receiver.

export type Role = 'sender' | 'receiver'

/** Both roles in their fixed order: sender first. */
export const ROLES: readonly Role[] = ['sender', 'receiver']

/** Per role: its name, a one-line explanation (upload box) and its colour classes (text, soft background). */
export const ROLE = {
  sender: { label: 'Sender', hint: 'the company that writes the newsletter', text: 'text-brand', soft: 'bg-brand-soft text-brand' },
  receiver: { label: 'Receiver', hint: 'the company it is written for', text: 'text-receiver', soft: 'bg-receiver-soft text-receiver' },
} as const satisfies Record<Role, { label: string; hint: string; text: string; soft: string }>

/** S3 → sender, R5 → receiver. */
export const roleOfFact = (factId: string): Role => (factId.startsWith('S') ? 'sender' : 'receiver')
