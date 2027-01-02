# Supervision rules

The generic supervision rules for an adopting deployment:
how work is staffed, watched, escalated, and recorded. Each
rule is stated once, here. A deployment's bindings file
names the roles below for its own systems — compute venue,
leased session, fleet capacity source, run-record store,
caller registry, work record, parent thread, verifying
party — and carries every named value (cadences, thresholds,
system names) the rules refer to. Repo files carry an
operative one-liner plus a pointer here, never a second full
statement.

A rule that depends on a compute venue states two forms.
Venue-present: the deployment runs leased sessions on a
venue. No-venue: there is no venue — work runs on the local
machine, the capacity source reports no sessions, and every
capacity rule binds vacuously. The same text is correct in
both worlds, and in any other venue shape (hosted sessions,
container instances) that fills the roles.

The same split governs tooling. A rule states the check
and the act, never the instrument: the conditions a
validation refuses, the read a measure takes, and the
record an act writes are the rule, stated in full; a
deployment's binding names the instruments. Where no
instrument exists, the agent performs the check by hand
from the stated conditions, and the verdict is the same.
Machine-form blocks in a plan or a record — its step and
question sentinels — are data for the instruments: where
none runs they are inert, left standing, and the prose
carrying the same content is complete without them.

The venue split is one case of the corpus's general
form. Any rule whose binding depends on an apparatus a
deployment or programme may lack (a venue fleet,
standing loops with scheduled roles, a search priced
over a declared space, the deployment's own supervision
machinery, a compiled pattern set, sentence-scoped text
evaluation) binds vacuously where the apparatus is
absent: the rule stands in the corpus, and it does not
fire. A section whose rules all bind on one apparatus
declares the apparatus at its head; a ruling inside a
general section whose binding is apparatus-bound
carries its apparatus on its census row. The reader's
test is the declaration and the row, never the rule's
wording: a rule generic in wording may be narrow in
binding, and it stands here under this declaration,
not under a claim that every programme runs the
apparatus.

## Index

- [The inline class](#the-inline-class)
- [Staffing](#staffing)
- [Blocked states and claimed instructions](#blocked-states-and-claimed-instructions)
- [Waits on external conditions](#waits-on-external-conditions)
- [The goal contract](#the-goal-contract)
- [Defect routing](#defect-routing)
- [Gap closure](#gap-closure)
- [Review and generation balance](#review-and-generation-balance)
- [Performance measures](#performance-measures)
- [Plan shape and fan-out](#plan-shape-and-fan-out)
- [Landing and records](#landing-and-records)
- [Gates](#gates)
- [Venue use](#venue-use)
- [Status vocabulary](#status-vocabulary)
- [The record never verifies itself](#the-record-never-verifies-itself)
- [Handler freshness](#handler-freshness)
- [State is measured from records](#state-is-measured-from-records)
- [Surface structure](#surface-structure)
- [Hard-stop floor](#hard-stop-floor)
- [Auto-rules](#auto-rules)
- [Code and documentation patterns](#code-and-documentation-patterns)

## The inline class

Four classes bind mid-task, unprompted; they are the inline
class, carried verbatim into adopting repos' entry-point
files by the synced fragment, and each is marked where it is
stated below:

- the hard-stop floor (Hard-stop floor);
- defect routing at diagnosis (Defect routing);
- claimed-instruction verification (Blocked states and
  claimed instructions);
- only a measure clears — an acknowledgement clears nothing
  (Staffing).

Every other rule binds at task start, at adoption, at
landing, or by design, and lives behind the read-order
pointer.

## Staffing

Staffing is measured against the work: the staffable
count of a program's work set sets the expected worker
count. Sessions are capacity only — they never set the
expectation, so it never shrinks when sessions drop. A
program running serial or one-deep while its staffable
work waits is a staffing defect, surfaced repeatedly
until staffed; idle sessions alongside waiting work price
the row, and placement is the lane's hands, never an
owner decision. Venue-present: the measure reads the
work set for the staffable count and the run-record store
for the workers observed; the fleet capacity source
prices idle capacity only. No-venue: the expected count
is the staffable count still, the local machine's own
parallelism is the capacity, and serial local work beyond
that capacity is not a staffing defect.

**Inline class — only a measure clears.** An
acknowledgement never clears a staffing row; only a later
measure showing the program staffed does. The same rule
governs every supervision row in this file: a row clears
on the measure that shows its condition resolved, never
on an acknowledgement.

A measure reads durable records, never a cache, a
liveness probe, or any other read that can flap
independently of the fact. An expectation whose trigger
is keyed to such a read is unmeasured from the moment it
is set. Every expectation names its durable source when
set; a trigger
with no durable source is a defect of the expectation,
not of the work it watches.

The staffable set is wider than the declared queue: a
program's queue is an ordered declaration of work items,
landed markers, and gated items — an item gated on a
marker is staffable only when its marker lands — and the
set also carries priced follow-ons, register follow-ups,
decomposition portions of queued items, and preparation
for trigger-bound items. The declared queue is a floor
for the staffable count, never its ceiling. When a
measure shows fewer distinct families in flight than the
staffable count, the continuation steer names unstaffed
items from across the set as a staffing commission,
staffed concurrently — queue order is the record's order,
never a staffing order, and no item waits for an earlier
item's staffing before its own begins. The commission
clears under the clearing rule above, and on nothing
else. Items leave the queue by amendment to the
contract: landed work is pruned, and a marker flips on
the landing it records.

Distinct families in flight are the count: a program's
staffing reads as the distinct work families it has in
flight, set against the staffable count — never as a run
total. The workers under the count are served split by
attribution — runs by the program's own coordinator
callers in the caller registry, and child workers, runs
by every other caller attributed to the program.

The count has a floor, and the floor is a number in the
standard: every program states a numeric staffing floor
— the least count of distinct families in active work
while staffable work waits — in its governing text. A
floor that lives only in a reminder body, a cron body,
or a seat's practice is not a floor. The floor's value is
the program's own, set at instantiation; the obligation
to state it as a number is the standard's. A measure
below the floor while staffable families wait is a
serial-staffing defect instance by definition, and the
row prices the floor, the families in flight, and the
shortfall.

The fleet is capacity, priced for idleness: the staffing
object serves every live session with its running-run
count across all programs as a capacity read — it prices
idle capacity, contention, and headroom, and never
denominates staffing. A live session carrying no runs
while any program is understaffed, or while runs queue
on another session, is a fleet-level row of its
own. Compute work spreads across every live session
rather than queueing on one, up to each session's
measured headroom: a passing disk face with a create
probe, a channel that answers, and live tenancy in
single digits. A session at its headroom takes no new
placement — work fails over or queues; it never stacks.
One live attempt per job per session: a successor
attempt fires only on its predecessor's terminal face or
verified absence, and re-fire stacking against a standing
attempt is the saturation mechanism — a defect of the
same standing as idleness, cured by thinning the standing
population (wedged, duplicated, and superseded attempts
terminalized), never by placing more. One run per session
while staffable families wait and headroom stands open
on that session is a serial-staffing defect instance by
definition. No-venue: there is no fleet, and this rule
binds vacuously.

Idle with work complete is its own class: a program
whose work record shows its referenced work done while
its work stands unlanded and nothing is in flight is
surfaced as idle-with-unlanded-work, with the minutes
since its last activity evidence.

A completed stage with no next stage staffed is a staffing
defect: a program terminal-done, or with its referenced
plan derived done, while its project holds approved
unstarted plans and it fields no workers, is surfaced
until the next stage is staffed or the program closes.

No lane is called idle from its record alone: before a
stall or staffing row reads a lane idle, the measure
cross-checks ground truth — the run-record store and the
work record's modified stamps on its referenced plans.
Work moving while the record stands frozen is a
missing-record defect of its own class, carrying the
evidence gap: the time since the lane's records last
advanced, read against the stall bound (a mechanism
default; its value is owned by the bindings layer).

Expected staffing is declared as lane records: one record
per lane, each a declaration with a lifetime. Declare:
the staffing seat posts the expected lane count and, per
lane, an estimated duration and its venue — the venue
field is always present, and none is a standing value for
authoring-side lanes, which count toward expected and
actual exactly as venue lanes do. A declaration is not
its own yardstick: the declared count is checked against
the staffable count, and a declaration below it is a
staffing defect in itself, priced by the shortfall.
Ping: the declaration stays live only while the lane's
records advance — run records for process-carried lines,
the work record's own movement for the rest — and a lane
whose records stop advancing raises its row at once. A
checkpoint stamp is not a ping: no declaration is kept
live by one, and no row is raised or cleared by one.
Renew: at the estimate's end the lane renews with a new
estimate or terminates; the record shows estimate against
actual and the renewal count. Terminate: only on an
explicit, checkable condition drawn from the queue's
marker vocabulary — never by silence, by expiry, or on
the lane's own say-so; an expired declaration with no
renewal and no termination condition met is an escalated
row, not a closed lane. A lane is not a session: its
venue-bound steps wait inside the lane's declared
gap-wait state, and a lane never ends, merges, or hands
its item back for want of a session — declared lanes
exceeding the sessions up is the healthy shape. The
measure cross-checks three signals — lane records, venue
run records, and worktree activity — and a disagreement
among them is a finding.

The measured record is the next estimate's analogy base:
landing records, per-phase prices, and fire statistics
are priced into the next estimate of the same class, in
every work form. An estimate that ignores a measured
sink of its own class repeats it. The evidence register
that holds the measurements is the pattern library's
recorded form.

Estimates are part of the record, carried on the surface
the work runs: every plan states the estimate per step
in the plan file; planless work carries it on its
register row, the row standing as the plan-substitute
with its formation membership and the gate it rides;
every todo states its completion-time estimate. The
discipline is mode-independent — it governs any stated
price in any artifact or message, and a price does not
escape it by the informality of its surface. Estimates
are stated
at the scale the work runs: a code edit is minutes, many
under five, and over thirty minutes is unlikely for an
edit — an edit estimated past thirty minutes is
debugging, or the step is split. An estimate is normally
under an hour; a longer one is legitimate only for novel
work, deep research, or language-model-bound work, and
the entry states why it takes that long and why the
estimate should not be lower. A longer estimate names
the class that floors it, from the closed set of
long-duration classes: an irreducible serial dependency;
work CPU-bound at the full worker count; memory-bandwidth-
or I/O-bound work; limited compute or capacity queueing;
network-held work; coordination and fan-in, including
tail latency; hard language-model or algorithmic
complexity floors; critic and verification runs; certain
browser work; debugging; and real-time observation
windows. The discriminator is universal: the elapsed
time sits at the class's floor with its bottleneck at
its measured ceiling, and any proposed shortcut names
what it surrenders. Duration claimed for serial-by-default
work, polling intervals, re-running from zero, lanes
queued behind sessions, manufactured approvals, or
transport round-trips is a justification in no class.

A plan's duration is its wall-clock: the critical path
through its steps under their declared fan-out, never
the serial sum of its step estimates. A step under a
declared fan-out prices at its longest lane's wall-clock.
A summed serial figure presented as a plan's size is a
mispricing.

Bundled scope is unbundled at pricing time: each part of
a bundle spanning design, build, verification, and
landing prices in its own register against its own
basis, and the stated price is the parts under their
declared composition — wall-clock where they run in
parallel, serial only where the dependency is real. A
bundle that cannot be unbundled has not been priced.

Selection over a population prices combinations, not
only items. A combination price carries its figures,
each marked computed or judgment-class: the candidates'
standalone values and costs, the marginal gain of each
against the standing set, the coverage the set reaches
and the residual universe it leaves, the overlap
between candidates, the bridge and complementarity
figure, the differentiation between candidates, and
the set total with its dominance flag and its
exhaustion denominator. The bridge figure is
judgment-class always, standing behind a named judge
and a falsification quota, never presented as computed.
No single scalar stands as a combination's price, and
additivity is a tested property of the specific bundle,
never a default: a positively valued item can lower a
bundle's value, and a price that assumes otherwise has
not been tested. A dominated set is selectable only
with a recorded reason. Combination pricing prices work
under the standing rules; a change to the rules
themselves is priced, if at all, as a judgment-class
figure through the amendment gate, never through this
form.

Work prices by category; the category carries the
number, and a step prices by naming its category. The
fast categories are the default register for plan work:
inventoried mechanical edit (a declaration plus a call,
a guard, a swap, over a censused surface): minutes per
item. Deterministic design and build (new code or text
whose shape follows a pattern of record, its edge cases
enumerable in advance): tens of minutes. Proof run
(dummy testing, gate and verification runs over a known
corpus): minutes, set by the corpus and the venue.
Coordination and fan-in (union formation, gate draws,
landings): minutes to tens of minutes. Generation- or
reading-bound work: computed, volume over the served
rate, never guessed. Each category's typical duration
carries its measured basis in the estimate evidence
register; a category with no basis recorded there is
unbacked and marked as such, never silently carried.
Once a census or inventory of an edit surface exists,
its edits price per item at the minutes scale; pricing
inventoried mechanical edits as craft work is a
mispricing.

The slow register — the benchmark class — is one
category among them: genuinely novel research, hard
open-ended debugging, frontier problems with no known
shape. It carries no typical duration: a price in it is
argued per step. A step enters it only with its
justification, at the boundaries below; a step priced
in it without that justification is the overestimate
defect in its categorical form. Bounded investigation
— a question
whose answer sits in the codebase or its docs, its
extent estimable — prices in the fast categories.

The slow register's boundaries: size alone meets none
of them. Novel work is work whose design has no existing
shape in the codebase to copy and whose failure modes
cannot be enumerated in advance; deterministic design
with known edge cases, a pattern of record, or an
inventory is not novel, however large. Deep research is
investigation whose extent cannot be bounded in advance
because the answer is not in the codebase or its docs.
Language-model-bound work is work whose duration is set
by generation or reading volume at its measured rate. An
over-hour claim that does not meet its class's boundary
is a mispricing, and the entry's why-not-lower addresses
the boundary, not the size.

Migration-class work — inventoried code edits over a
known surface — fits a one-hour wall-clock cap for its
edit phase, after initial dummy testing on the known
edge cases; where it cannot fit at minutes-per-edit
pricing, the lane split widens until it does, lanes
being capacity-bound, not seat-bound. Residue that
cannot price as an edit is named as not-an-edit — a
decision to take, a semantics requirement discharged
in the design step — never absorbed into an estimate.

Proof is priced by the failure mode's direction. For a
continuously-used system whose failure modes are loud —
a refusal, never a silent wrong action — dummy testing
against the contract is the primary proof, and
exhaustive up-front discovery is over-priced: residue
surfaces on first real use and is fixed then. Static
discovery is priced only for silent-direction changes.

Prices stated in rulings and decisions obey the same
discipline: wall-clock under the declared split,
per-item against an inventory where one exists, and an
over-hour class only at its boundary.

A price is re-derived when its basis changes:
exploration completed, an inventory landed, a pass run,
or scope partially consumed each void the standing price.
Repeating a price is re-deriving it — a price carried
into a later artifact or message stands only if it
survives re-derivation against the current basis. A
figure relayed as an inherited label is a defect of the
same class as an unjustified overrun. The overestimate
defect names in every mode; wherever a price is stated,
the remedy is the same: re-price at the work's actual
size, or name the long-duration class and the boundary
it meets.

The numeric anchors in this passage carry their basis
in the same register (`docs/estimate-evidence-register.md`);
an unbacked anchor is struck or marked, never silently
carried.

An item that passes its estimate without completing is
overdue: the owning thread actuates on it — re-estimates
it with the reason stated, staffs it, or escalates it —
rather than merely reporting it again. The estimate lint
reads the plan and todo surfaces the tree itself
declares; an entry with no estimate, an estimate over
thirty minutes without its justification, and a
justification naming none of the long-duration classes,
are findings.

Actuation is part of the measure: a supervision steer that
cannot reach an agent able to act is itself a defect after
one failed cycle, never a silent loop. When the dispatch
consumer reports a delivery failure for a send addressed
to an understaffed program's thread, the next
supervision report carries an undeliverable row for that
program addressed to the parent thread.

Escalation is timed, to the parent: a row starts in the
lane's hands; a row still unstaffed after the escalation
interval (a mechanism default; its value is owned by the
bindings layer) escalates to the parent thread and stays
escalated until a measure shows the program staffed.

A stall is a seat-form defect, not a staffing event. A
line held by a seat — a thread doing the work itself —
stalls when its records stop advancing, and the stall
convicts the form, not the seat: the cure is re-homing,
the stalled line's work moved to a process — a scheduled
job or a venue run — whose runs are its measure, with
the seat returning to directing and verifying. No
supervision instrument names, creates, or expects a
successor seat: a replacement seat inherits the stall's
cause. A checkpoint stamp
is never work and never evidence of work, and no row is
raised, cleared, or priced by one. Process-carried lines
are measured by their runs — run records, terminal
states, collected outputs — and a process that stalls is
a run defect under the venue and job rules, cured at the
process. A stalled seat-held line not re-homed is a
defect row naming the owning coordinator's non-response,
addressed to the parent thread. Two standing mechanisms
exist only to feed the retired seat cadence and are
cured by their owners under this ruling: a work-record
harness arming a progress schedule on a seat-held item
at its doing transition, and a scheduler cadence check
over coordinator-held lines. A verified owner-gated wait
is not a stall, and it is not non-response.

The evidence is priced: every row serves its measured
sentence — active workers, child workers, per-session run
counts where a venue exists, idle-session minutes while
any queue waits, and the evidence gap — and every
stall-class row carries its stall duration, measured from
when supervision first saw the row, alongside the measured
size of the work it interrupts: the jobs run in the
window, the workers fielded, and the work's own expected
duration where a plan states one (unstated serves null,
never a guess). An escalation shows when the stall
exceeds the work it interrupts.

Owner-waiting outranks queue position: a deliverable the
owner has commissioned and asked for by name is not
ordinary queued work. Its commission stamp is a
first-class fact, tracked apart from the queue: an
owner-waiting declaration lives in the work-record
goal store — the deliverable's name and its commission
time, sticky until cleared explicitly. Routine machinery
cycles never legitimately hold an unstaffed owner-waiting
item, and an authoring-class deliverable (no venue, no
gate) has no capacity excuse at all. A declaration with
no staffing measure for its program and no lane record
newer than the declaration, one check cycle past the
commission, is a defect row addressed to the parent
thread from the first report that can draw it — it does
not wait for a stall pattern, an escalation timer, or
the owner's second ask. A status ask about an
owner-waiting item is priority traffic for the owning
thread — the answer precedes lane work — and an ask the
lane's record has not answered one check cycle later is
its own row to the parent. Both rows serve the wait's
price in minutes since the commission stamp; neither
depends on the fleet.

The mechanism is generic and registry-driven: one
evaluator supervises every program the same way, and
everything program-specific — the lanes' handles, the
supervision cadence, the staffing band, the escalation
bound, the venue, the standing rule text — is a
declaration in the supervision registry, never a
constant in the evaluator. A program onboards by
declaring its row; its values bind its lanes only.
Declarations arrive two ways: onboarding, and arming —
a work item's transition to doing arms a registry row
for it from the work record, and a terminal transition
retires the row. An armed row no record advance has
named after two cadence intervals is itself a row: work
armed and silent. Worktree presence is filesystem ground
truth alongside the records: declarations name the
program's worktree roots, a standing worktree is
unfinished work whatever any earlier claim said, a
program that reads done does not clear while its trees
stand unlanded, and a standing tree with no armed row
and no done work is an unarmed-work row. A retiring tree
after a verified landing corroborates the disarm.

## Blocked states and claimed instructions

**Inline class — claimed instructions are verified, never
believed.** A blocked or stand-down state whose basis is a
claimed owner instruction must cite the owner's actual
message (thread and time). An uncited claim is a defect,
not a state, surfaced as its own row priced with the
frozen duration and addressed to the verifying party from
the first report; the verifying party holds the owner's
actual traffic, and the claim's verdict follows the
evidentiary rule (The record never verifies itself). The
row never escalates to the owner as a question. A
cited claim is a state and draws no row.

Blocked is a supervised state, not an exit: only the
closed and hard-blocked states leave the ping set. Every
blocked record carries its cited basis and a verification
stamp; a blocked record with no stated basis draws its own
row to the verifying party, as does a citation the
verifying party has not stamped past one check cycle.
Neither class waits on the fleet.

## Waits on external conditions

A wait on an external condition — a session appearing, a
service restoring, a landing completing, a blocker
clearing — is a staffed posture only when it is
registered and armed. Registered: the wait is recorded
where supervision reads, naming the condition, the
waiter, and the act that fires when the condition clears.
Armed: the wait carries its own motion — a watcher or
retry keyed to the condition's durable record, or
checkpoints on the cadence naming the wait's state. A
wait parked on a status line, with nothing armed and no
cadence of its own, is not a posture: at the second
missed interval it is an idle defect, whoever owns the
wait, and it prices from when the condition in fact
cleared, as the durable records show it.

Clearance fans out to the register: when a condition
clears, the notice goes to every thread that registered
a wait on that condition, not only to the routes that
happen to be open at the time. The unreached wait is a
defect of the clearance, and it clears when the notice
is delivered, not when it is sent.

## The goal contract

Every program runs under one goal contract: the template
below, instantiated once per program in each of the
contract's two operational homes — the scheduler's job
definitions, as the header block of every program-serving
job body, and the work record, on the program's bundles
and todos. No other home carries a contract. The
supervision layer reads the work-record-carried contract
as its declaration source and dispatches continuation
pings against it.

The six fields:

- **Objective** — the outcome, in one or two sentences.
- **Complete when** — a verifiable condition: a landed
  SHA, a verdict record, a measured count. Never an
  impression.
- **Blocked only when** — a named hard stop, a genuine
  owner-only decision, or a verified external blocker.
  The claim carries its cited basis, with its time, and a
  verification stamp; an uncited or unverified claim is
  void (The record never verifies itself). Sequencing
  choices, agent-clearable waits, and matters already
  decided are never blocked states.
- **Work record** — where progress is measured: the record
  the cadence reads.
- **Cadence** — the supervision interval at which a
  line's records are read. A line whose records have not
  advanced across the stall bound is stalled; a stall on
  a seat-held line is a seat-form defect (Staffing),
  never a successor seat. The cadence is a mechanism
  default; its value is owned by the bindings layer and
  substituted at instantiation.
- **Continuation** — a step landing staffs the next in the
  same movement; a turn ends only with work in flight, a
  complete report, or a blocked report satisfying the
  Blocked only when clause. An acknowledgement does not
  clear a stall; measured movement does.

Fields-only variance: exactly four things differ per
program — the program name, Objective, Complete when,
and Work record. Blocked only when, Cadence, and
Continuation are verbatim in every instantiation; a
handwritten variant is a defect.

Start gate: a job body or work-record item with any
contract field empty is not created, armed, or staffed.
The starting thread restates the Objective verbatim in its
first progress record.

Goal and plan files are pointer-only. A goal file — and a
plan file in its header and standing sections — carries
only what changes by decision: the commission (scope,
boundaries, what the work owns); standing rules by
citation to their single home, with the goal's own
operative rules stated once; the records of record (the
named files where the work's state, findings, and metrics
live); and owed items in checkable form — each open item
named with the record that discharges it, so an item
whose discharging record exists is stale by construction
and sweepable mechanically. Results live in the work's
record files, never in the goal file: no state lines, no
copied counts, no pass states, no version numbers of
other files' contents, no in-flight compositions. A
volatile fact is cited as a pointer to the file that
owns it, never copied.

## Defect routing

**Inline class — route at diagnosis.** A defect in one of
the deployment's shared infrastructure systems is notified
to its owning thread with a fix commission at diagnosis —
never held for a hand-over, a closeout, or a defects list,
and never fixed ad hoc in the consuming thread. A defect
post naming such a system carries its routing — which
system, which owning thread was notified, when, and the
evidence pointer — or the post is incomplete. The measure
cross-checks and surfaces a visible-but-unrouted defect as
an unrouted-defect row addressed to the diagnosing lane,
escalating to the parent thread on the timed pattern; the
row clears when the notification exists, not when it is
acknowledged. The class does not depend on the fleet. The
bindings layer names the shared systems and their owning
threads.

## Gap closure

The sweep that closes gaps is the supervising sweep
itself: the classes below are its measure classes, and
the sweep is their sender. A gap is a measured condition,
never a thread's self-report — the records that constitute
it are the work record's todo files and checkpoint stamps,
the run-record store, and the fleet capacity source
(Staffing). Only a measure clears a gap row (Staffing);
an acknowledgement clears nothing.

The classes: idle, serial, stall/seam, orphan,
unreported, terminal, unlanded. Idle is armed or doing
work with no record advance past the stall bound and no
verified blocked basis (Blocked states and claimed
instructions); on a seat-held line its disposition is
re-homing, never a successor seat (Staffing). Serial is
a program with parallelizable work running fewer than
two active workers while a live session sits idle
(Staffing); stall/seam is a step complete at lane level
whose next step is unstaffed, or a landed hand-back
nobody consumed (Plan shape and fan-out).

Orphan, two shapes. The derived shape: a run record with
no payload finish whose evidence is stale past the
program's window — the launch-lost shape (a launch that
died while the runner still holds the record) and the
stuck shape (a non-terminal record whose evidence stopped
advancing). A record in flight on fresh evidence is not
an orphan; a finished record is not one either. The
underivable shape: a terminal record whose result was
never collected. The record alone cannot tell "nothing to
pull" from "never pulled" — a job that declares no
outputs pulls nothing — so that shape stays a coordinator
act until the record carries the job's outputs
declaration, and is named as a residual wherever the
orphan class is reported, never silently dropped.

Unreported: work landed or complete that has not been
surfaced to its waiter. The owner-waiting rows carry it:
a waiter with an unanswered ask outranks queue position.

Terminal: a run record in a terminal shape its owning
program has not consumed. The shapes: a payload finish
in state failed; a record closed into state orphaned by
its terminal event (the hours before the event are the
orphan class's ground); and a record in state complete
whose declared outputs were never recovered — the
derivable face of the orphan residual above. Recording
is not consumption: consumption is
the owning program's own record — a todo, a pass record,
a lane or coordinator record at the program's declared
locations — citing the run in its terminal state. A
terminal run at least one checkpoint interval past its
terminal instant (the program's declared cadence) with
no such citation raises the row to the owning
coordinator; it re-surfaces every run of the measure
until the citation lands, and escalates under the
program's declared escalation bound like every other
class. A clean completed run never raises it; a
non-terminal record is the orphan class's ground, not
this one's. The sweep is the class's only consumer — no
per-program watcher and no second surfacing surface is
built for it. Attribution is by caller, and a program
whose runs ride a caller that is not its slug stem
declares its caller stems in the registry.

Unlanded: a build the owning program's own record
claims complete whose commits are not on main. The claim is a
progress-checkpoint line naming the commit beside a
completion word, and the measure is ancestry: the sweep
checks the named commit against main, never the claim's
own word. A gate verdict is not a landing, and a branch
push is not one either: the transport branch is the
landing vehicle, not the landing. A claim at least one
checkpoint interval old (the program's declared cadence)
with the commit still off main raises the row to the
owning coordinator; it re-surfaces every run of the
measure until the commit lands, and escalates under the
program's declared escalation bound like every other
class. The row clears on the landing itself — ancestry
flipping — never on a later checkpoint's say-so. A claim
whose commit cannot be measured (unknown object, no repo
derivable from the record) raises nothing: honest absence
over a guessed row. The record vocabulary matches the
measure: a built-but-unlanded cure is recorded "built,
unlanded", and "complete" and "completed" in a checkpoint
are reserved for landed-on-main.

The actuator ladder, in order; a message alone is the
weakest form and never counts as the act by itself.
Self-collect: for a terminal-but-uncollected record, read
the result and deliver it with its verdict — for the
underivable orphan shape this rung stays a coordinator
act. Direct commission: steer the owning coordinator
carrying the concrete next act, drawn from the program's
own plan and records — the named step, its inputs, and
the output that proves it started; never a status
request. No direct-to-lane channel is invented: lanes are
ephemeral and no registry route names them, so the
direct-lane rung routes via the coordinator. Continuation
and re-homing: when a step's landing is verified in the
record, the next step is staffed in the same movement;
when a stalled line is seat-held, the actuation is its
re-homing to a process (Staffing), never a successor
seat. Verify the act: every actuation records an
expectation — the specific ground-truth change that must
appear by the next run. The next run checks it; an
unmet expectation
escalates the channel (coordinator note, then defect
report to the parent thread naming the non-response) and
re-actuates in the same run. A gap actuates at most once
per hour while unchanged, unless its expectation failed
verification — a failed expectation always re-actuates
immediately. Utilization accounting: each run, per
program, whether it had at least one active worker while
open work stood. The hourly roll-up reports the fraction
of the last four hours each program spent doing nothing
while work stood open — that number trending to zero is
the sweep's success measure. The fraction is computed at
report time from the todo files' full checkpoint history
plus the run records, not from sweep state, which carries
only the latest checkpoint per lane.

An idle venue is a defect, not a state (Staffing). The
sweep actuates placement in the same pass it measures
the idleness: it commissions the owning coordinator or
lane to place the waiting work on the idle venue, expects
a run record on that venue by the next pass, and reports
the venue, the waiting work, and the non-placement to the
parent thread when an idle venue survives a pass
unplaced. A thread awaiting a run's completion does not
clear the defect while other staffable work could ride
the idle venue.

The sweep's armed rows are the check. The limits are the
hard-stop floor (Hard-stop floor): never push, never send
anything external, never approve a hard stop, never start
or kill a session.

## Review and generation balance

Apparatus: standing loops. These rules bind where a
programme runs as a standing loop with scheduled roles;
elsewhere they bind vacuously under the front matter's
declaration.

**Layers are declared.** Every role and every schedule in
a loop's scheduling spec declares its layer on the surface
that carries it (the roles place for roles, the loop
config or schedule inventory for schedules):
generation/execution, or review/coordination. The layer is
the layer of the function's primary output: the work
itself is generation; a determination about other work (a
verdict, a merge decision, coordination) is
review/coordination. Under the test, merging and the chair
stand in review/coordination, research stands in
generation, and register upkeep splits by its output
(content it produces is generation; a determination it
renders is review). A role or schedule carrying no layer
declaration is a defect of the scheduling spec. Roles
count as they stand in the roles place, one charge each; a
movement of a role is not a role, and splitting a role's
movements into named rows without separate charges does
not multiply the count. A review act riding inside a
generation role's checklist or schedule counts to the
review layer: the layer follows the act's output, not the
seat that carries it.

**The budget.** Review/coordination capacity is capped as
a share of the loop's total scheduled capacity, counted
two ways: scheduled wakes, and standing roles.
Review/coordination stands at or below 20 percent of
scheduled wakes, with 10 to 15 percent the target band;
standing review/coordination roles number no more than
standing generation roles; no coordinator or reviewer
seat stands over fewer than 4 producing seats, and a seat
over more than 12 is a presumptive queue. A wake is one
firing of a schedule; an event-driven schedule's rate is
its firings over the trailing window the instance
declares. Where run records expose durations, the review
time share stands beside the wake share, and a divergence
between the two shares is itself a finding: a wake is one
firing whatever its length, so the wake share alone is
blind to consolidation into fewer, longer wakes. The standing-role share counts standing roles
only; builders fielded per run stand in neither count. A
share over the cap stands as a named, priced item in the
owning programme's register, owned by the programme's
chair and actuated on the gap-closure ladder; only a
later measure at or under budget clears it.

**Cadence decoupling.** Review runs slower than generation
by construction. A heavy review prices against a cycle of
landings, not against each landing; the per-landing light
pass covers only the landing's own delta. A challenge
route (a standing route that fires a challenge, audit, or
review act on an event of a class) fires on deviation from
the standing state, or on a sample the instance declares,
never on every event of its class. Safety-class per-event
mechanisms stand outside this clause and fire per event
under their own rules: amendment triggers on a bypass or
false negative, per-cycle falsification quotas, and
incident rows on a completeness map.

**One reviewer seat.** Standing review functions stand in
one review role whose instrument rotates by the instance's
declaration; parallel standing review seats (a verifier
seat, an auditor seat, a disposition seat held apart as
standing schedules) are a defect form. Episodic instruments
are not standing seats: a blind specialist panel convened
for a promotion cycle is an act of the review role,
parallel and isolated as its mechanism requires.
Coordination is a duty inside the producing loop's chair
act, not a standing schedule of its own, unless the loop's
instance spec prices the exception on its face. The chair
is an identity distinct from the producer and from the
verifier of the work it chairs, and the per-act
independence floor stands under every form: a disposition
is owned by a verifier distinct from its producer.

**Dispatch precedence.** Generation and execution dispatch
first; review and coordination draw from the capacity that
remains and never starve a producer. A form that reserves
capacity for governance ahead of production is the inverted
form and stands as a defect: governance is capped, never
reserved.

**Sunset.** A review layer admitted for a defect class
carries the class's standing count on its face. When the
class stands empty for the number of cycles the instance
declares, or for 3 cycles where the instance is silent,
the layer retires, or re-justifies on the record with the
count that sustains it. The count the instance declares
carries its basis on the layer's face; a count declared
without a basis reads as undeclared. A re-justification
prices the class's remaining instances one by one;
re-filing a cured defect as a new instance of the class
is a defect of the register, not an instance of the class.

**Builder count is a dispatch decision.** How many builders
a run fields is decided per run at dispatch and recorded on
the run's face. The count derives from inputs read off
the scheduling surface the harness declares (its payload
setup and spacing), not from the run's own assertion; the
run's face records the values read and the surface they
were read from. The declared spacing times the count covers
the run's window, capped by measured headroom (venue
headroom where a venue stands; where none stands, the
local machine's own parallelism is the capacity). The
price is bounded on both sides by two named failure modes:
too few builders and the run's time goes to idling; too
many against a drained register and the surplus does
shallow work, or never triggers the producer at all. A
fixed standing builder roster is the same defect form as a
fixed standing review roster: both freeze a number the
work's shape sets each time.

**The review charter is edge cases.** Challenge and review
are chartered for the boundary states generation cannot
see from inside its own pass: the empty register, the
exhausted detail or query, the class boundary. Blanket
per-landing review of ordinary work is outside the charter.
The empty register is a seam in the cycle, read by rule:
the builders have drained the tickets and reassignment has
not yet landed. It is not a defect signal, not a broken
feed, and not the programme standing finished. The seam
interval (drain to refill inside the reassignment lead
time) is not idleness under the idle measure, not a
completed stage under the staffing measure, which reads
across the seam, and coverage over an empty owed set is
undefined at the seam, not a finding. The exhausted detail
or query reads the same way: the generator has worked the
item out, and the next act is reassignment to the next
item.

**The trigger and the exhaustion guard are one rule in the
generation layer.** The rule's unit is the register. A
builder whose own tickets complete first pulls or steals
from the standing register; the producer trigger fires on
the register's drain, at the reorder point: when the
remaining work crosses the cover for the reassignment lead
time the instance declares, the trigger fires, above zero.
The cover's price stands declared: the p90
signal-to-refill latency, in cycles, times per-cycle
consumption, floored at one full refill cycle; the price
stands as a declared constant until the seam record's
event series accumulates enough to recompute it.
A register that reaches literal zero has failed at the
trigger's placement, not at its builders. Triggering is
part of the builder's act, not an optional escalation: on
the drain, the builders standing on it fire the trigger.
The producer's next act stands in two branches:
reassignment, drawing on the staffable set and the dispatch
fallback order, where that set holds work; and the supply
act (a seed draw, a remainder draw, a discovery draw or its
advance) where it does not. Where neither branch yields
work, the seam's lawful content is the standby content the
instance names in advance, drawn from the loop's priced
fallback queue (a free-text catalogue of standby kinds
does not stand), or a declared wait on the
discovery cadence; standby content so named is not shallow
work. The guard is the rule's other face: never pad an
exhausted item (combine, tighten, or move to the next
item); shallow work is what fills the gap when the trigger
does not fire, and a drained register with no trigger on
its record is the shallow-work failure in standing form.
The loop's seam record carries trigger events and refill
events, and refill events join to the register's next
non-empty state: a seam record whose refills do not join
to a register state stands as a defect of the record. So
unfilled triggers and signal-to-refill latency
compute from the same record that decides the standing-form
failure. One unfilled trigger is a datum; two consecutive
unfilled triggers on one register stand as a priced
starvation item, and a single trigger crossing the cover's
latency bound converts at once. The record carries the
events per trigger; the measure's face carries the latency
distribution per register. Where no mechanical checker leg reads the
exhaustion guard, the seam record is the class's detector.
A seam failure whose cause is determined upstream is cured
upstream: no builder-side instrument (the builder bound,
the cadence-gap signal) reads a starved interval against
the builders. Review touches an exhaustion claim only when
it is disputed, as an edge-case determination under the
charter: a dispute is raised by any seat or by a mechanical
finding, to the review role, on the item's record, and it
never gates reassignment; the trigger fires, reassignment
proceeds, and the determination rides the item and its
record.

**The cadence gap is a diagnostic.** A run ending
materially inside its cadence window is a priced signal:
materially inside is a duration under one quarter of the
window, a mechanism default the instance re-prices on
measured evidence. A single short run is a datum; the
signal stands on the pattern, read as a distribution and
localized before any cause is assigned: clustered on one
builder, suspect shallow closes and read that builder's
rework; clustered on one work type or assigner, suspect
undersized pulls and cure at the reorder point; system-wide,
suspect a thinning upstream queue and run the pull-signal
check. The cause stands in a closed list, each cause
carrying its owner on its face: under-pull (the assigner
and dispatch side), shallow work (the builder),
nothing-to-pull (the system and upstream),
completed-at-bound (no fault). Additions to the list are
amendments to the list itself. The signal is never read as
efficiency by default and never as a finding against the
builder until its cause is determined. The measure reads
run records (start, end, cadence); it is distinct from the
stall measure, which reads record advance: a run is not
counted under both for the same interval, and the gap
signal is the lower-side detector of the builder bound.

**Detection.** The layer-balance lint reads the scheduling
spec and warns where a share crosses the budget or a
structural signal stands (four or more sequential review
layers on a routine item's path; no zero-human-reviewer
lane for machine-checkable work; no exception or sampling
lane on a standing stream; a review seat over fewer than 4
producers; review holding over half the skill tree). Its
findings are a warnings leg: they name the schedules and
roles carrying the excess and never fail a gate. The
lint's skill share derives from the registry's catalog in
target mode, not from the measured repo's assertion; an
input document standing empty reads as refused, never as
compliance. The review-path facts stand as the chair's
declared assertions until a surface collects them; the
lint reads them as declarations, and its verdicts carry
that basis.

## Performance measures

Apparatus: measured search. These rules bind where a
programme's work is priced exploration over a declared
space; elsewhere they bind vacuously under the front
matter's declaration.

**The reward is coverage times quality.** A loop whose
work explores a space is rewarded on verified coverage of
a declared space, times within-cell verified quality:
newly covered cells score; an artifact landing in a filled
cell scores only by beating that cell's incumbent, and a
near-duplicate scores zero. A count of artifacts created
(queries, tickets, features) is never a reward: splitting
one hard item into shallow ones raises the count and moves
nothing. The space stands declared before the run, and
coverage cannot exceed it. An amendment to the space
re-bases the denominator: coverage stands dual-reported
against the space as declared at the run's start and as
amended, so splitting a cell cannot manufacture gain. A
cell counts toward coverage only at or over the per-cell
support floor the instance declares; an elite under the
floor is a candidate, not coverage. A feature or item
counts only where it retires priced remainder or fills or
beats a cell; on addition alone it counts nothing.

**The bar is a floor, not a reward.** A threshold bar (a
precision bar, a quality bar) survives in exactly one
place: the within-cell quality floor. A cell counts as
covered only when its elite clears the floor. The bar is
never the run's reward and never its stopping condition;
a run rewarded on clearing a bar once will clear it in
the easiest region and stop, and a score delta on a fixed
frame is mostly noise selection against the frame.

**Gain stands beside its remainder.** Every reported gain
carries its gain curve (new coverage per unit work) and
its priced remainder: a Chao-style estimate from the
singleton and doubleton counts, whose counts freeze at
discovery (a re-entry does not rewrite them) and which
stands reported as a biased floor on the remainder, never
as an exact count. A flattening gain curve is the
mathematics of a filling space, not a worker failure; a
small improvement reads against the remainder that stands
beside it or it does not read at all.

**Stopping is three computed tests.** A run stops when
all three tests pass, and on no other signal: coverage
completeness against the declared need; the trailing gain
slope against the priced cost of continuing; the
estimated remainder against what stands found. Running
once and stopping, and stopping when the score improves
by a bit, fail all three visibly. The tests' own constants
(the declared need, the cost of continuing, the trailing
window) stand as priced declarations carrying their basis
on the measure's face; a constant without a basis stops
nothing.

**Verification is blind, and counter-measures pair.**
Where a measure carries reward, the producer does not see
the whole verification frame: grader visibility is the
largest measured lever on gaming. Every reward stands
paired with its counter-measure: coverage with the rework
or defect rate of covered cells, yield with the
near-duplicate share. A measure standing unpaired is a
defect of the measure.

**The form follows the space.** A space that admits
arithmetic coverage takes the quantitative form above. A
space whose yield is generative takes the form its
enumerability verdict gives it: where the yield derives
from figures the loop already computes, the measure is
the derived figure vector read with its gain curve; where
it does not, grading stands independent (assigned by a
verifier, blind where the frame allows). Effort is a cost
measure and never a reward component: grading it pays for
spending. A declared level over a yield vector is a
display label, never a reward form: the compression
destroys the marginal-gain arithmetic the measure runs
on. Self-grading stands only where a counter-measure
watches it, and never as a measure's primary source.

**Starvation is measured.** Producer starvation stands on
the seam record the balance section creates: unfilled
trigger count, signal-to-refill latency, and starvation
time at the consumer, priced by the seam clause's own
rules (the reorder cover, the two-consecutive-triggers
item, the per-register latency distribution). Where the
producer feeds the constraint, starvation is priced as
lost constraint time; where it feeds a non-constraint,
buffer penetration is the watch. Cures stand upstream in
supply, in order: buffer and reorder-point placement;
upstream supply work outranking all downstream work,
review included, while the producer starves; the
discovery cadence sized as supply, its period covering
consumption over the refill latency with a safety factor.
A starved interval is never read as a producer
performance finding: starvation is a system state owned
by whoever owns the supply. A starvation measure whose
event surface stands unpopulated stands
blocked-unverified: it is adopted as a declared form with
its collection act named, and no verdict reads from it
until the events stand.

## Plan shape and fan-out

Every plan carries its parallelization as a ruling: the
lane split over already-landed contracts, and each serial
exception with its named shared file or shared state. A
plan with no parallelization ruling is unfinished.
Adoption executes the plan's stated split and does not
re-derive one; plan numbering is not a dependency.

The fan-out's form: the ruling states what is serial
first, if anything, then the fan-out. The fan-out is N
editors over M worktrees — the plan declares its editor
count and its worktree count independently, editors share
worktrees, and the pairing of one worktree per editor, N
equal to M, is excluded. The worktree count is a
formation decision, bounded per formation group against
a current base, never derived from the editor count.
Editors are spawned when the fan-out is declared, before
the serial prefix completes: they wait for the go,
gathering the context their branch touches, so edits
begin the moment the go arrives. Editors composing over
shared worktrees
collide as they go, in the open, rather than at a landing
boundary, and the composed tree gates once. Its
wall-clock is that ruling's critical path: serial prefix
plus longest parallel branch plus fan-in.

One executor per plan: an adopted plan names its executing
lane in its header, before its first edit — that edit is
the claim. A lane that finds a plan claimed by another
lane, or uncommitted changes on a plan's critical files,
stands down and surfaces the collision rather than
building in parallel on the same files. An open offer to
execute is completed by naming the executing lane when the
offer is taken up; an offer taken up in two places executes
on the first claim.

Formations are bounded by construction: worktrees and
branches are commissioned per formation group against a
current base — the rows of a group share one worktree and
its transport — never one long-lived worktree per row or
per base. A formation that outgrows its group's bound
splits by file-set, not by row.

**Branch and worktree populations.** The bound is a
continuous condition, not only a formation-time decision:
a repo's branch and worktree population stays small, so
every branch standing can be named with its intent, its
base, and its landing path, and work of one intent —
features, probes, and edits of similar intent — shares
one worktree and one branch. A population past that
accountability is the harm the bound exists to end:
stale work rides the uncertainty to main, merged not on
its merits but because an exception let it be kept past
its expiry. The trimmer's cap is the enforcement of the
bound, and its drops are by design, not a malfunction: a
dropped branch that seemed important is the discipline
working, and the defect in such an event is the population
that made the branch unaccountable, never the drop.
Preservation is by landing — merge to main, or the archive
grace form for a named restore — never by lingering: a
branch that was never landed has no preservation claim.
No exception holds a branch past its expiry.
Enforcement acts within the scope its charge was proved
against — the guarded-discharge form: the trimmer executes
its disposition and self-verifies it inside the population
it was charged over, and a charge proved against one scope
discharges nothing outside it.

The passage states the discipline and two forms of its
enforcement. Mechanism-present: where an enforcement
mechanism executes the bound, the enforcement sentences
bind as stated. Mechanism-absent: the enforcement
sentences bind vacuously, and the grouping principle
stands as the discipline's statement without an
enforcement claim behind it.

Prerequisites are data, not prose. Every step carries a
machine-readable block declaring the todos it mints and
the prerequisites those todos carry — todo ids anywhere
under the same goal — and its fan-out or its serial
exception. Succession is read from the declared
prerequisites, never from plan order or numbering.
Adoption validates the plan first — no prose-only steps,
no undeclared prerequisites, no dangling or cross-goal
edges, no cycles — and arms the initial frontier in the
adoption act: every todo whose prerequisites already
read satisfied is stamped armed, so the full parallel
start is exposed at adoption. A todo's move to done
re-evaluates the goal's graph in the same act and arms
what it completes. What stands armed and unstaffed is
read from the one evaluator, never re-derived from plan
prose by a watcher.

Serial-plan detection at adoption: fan-out is measured
when a plan is adopted, not when the owner audits it. An
adopted plan whose remaining steps are contract-
independent and which fields fewer lanes than it has
independent steps is an understaffing row at adoption
time, escalating on the timed pattern. Lanes are counted
from the live statuses sharing the plan reference; the
step counts are declared on the status references (steps
open, steps independent), and a plan with no declaration
draws no row rather than a guessed one.

Experiment series are appraised, not narrated. A
programme whose work proceeds as a series of trials —
items priced against a population, modified, and
written off — appraises the series under the
retrospective procedure (the retrospective_analysis
skill): write-offs earned against the programme's
declared modification ladder, the series classified
progressive or degenerating on untouched-material
prices, exhaustion claimed only over a compiled
never-tried inventory. A narrative review of a series
is not an appraisal, and a write-off that stands
without its ladder audit is an unearned write-off
wherever it is recorded.

## Landing and records

Landing moves the record: whoever lands work that
completes another plan's step updates that plan's record
in the same turn, or notifies its owning thread in the
same turn — a record lagging its landing is a defect of
the landing, not of the record-keeper. A gate-green,
self-contained delta lands incrementally as soon as it is
green; holding green work for a whole-branch landing needs
a named shared-state reason, stated where the hold is
recorded.

Landing order between parallel streams is agent-clearable:
when streams serialize on a measured overlap, the owning
threads choose the order — gate-complete first, ties by
rebase and re-gate cost — and execute it. It is never
escalated as an owner blocker; only scope,
outcome, and the hard-stop classes go to the owner.

A landing is complete only on the target ref, never at
commit creation. The seat moving the target ref names the
expected current value, and the move fails closed when
the ref no longer holds it: another seat's landing is
never overwritten, reset over, or orphaned by a parallel
move from the same base. On a moved ref, the landing
re-forms on the new tip (rebase or cherry-pick), re-gates
the affected surface where the new tip touches it, and
moves the ref again under the same expected-value rule.
Before the landing is reported, the seat reads the target
ref back and verifies the landed commit is its ancestor;
where the ref is published, the same ancestry check runs
against the published ref. A commit that is not an
ancestor of the target ref is unlanded work, whatever its
gate verdict, and is recovered onto the current tip in
the same movement that discovers it.

Cleanup is part of the landing, by default: the seat
that lands work removes its working tree and deletes its
branch, on every face it pushed to, in the same act as
the landing; a line that ends without landing —
completed, abandoned, or superseded — is cleaned in the
act that ends it. A landed branch or an ownerless
working tree left standing is a defect of the seat that
made it, cured on detection by that seat. Deletion
verifies provenance first: ancestry where history is
intact, patch-equivalence where a rewrite broke
ancestry; what cannot be proven landed or owned is
reported to its owning seat, never deleted blind.
Periodic cleanup machinery is the backstop for what
seats miss, never the mechanism of record: an estate its
seats keep clean gives that machinery nothing live to
mistake for residue. This paragraph is the default form:
an owner's explicit preference for a repo or a line
overrides it, and the override is recorded where that
repo's own rules live.

A migration is not landed while the code it supersedes
still runs or can still be read as a source of truth:
superseded code is dropped in the migration's own
landing act, never kept standing beside its
replacement. A bypass over it, a skip or a route-around
that leaves the old form in place, is itself a shim,
not a landing: the check passes while the superseded
form keeps standing as a readable truth, and a later
reader prices the frozen form as if it were live. The
landing act deletes the superseded code, or the
migration stands unlanded and says so on its face; a
form that cannot be deleted in the act names its
blocker there, and the migration carries unlanded
until it can. The deletion's breakage is its detection
working: what still needs the old form breaks when it
is deleted, the break surfaces in the landing act and
names its dependent, and the dependent is re-pointed
at the live form in the same act. A break the deletion
causes is a finding the landing cures, never grounds
for restoring the superseded code or converting the
deletion into a bypass; the rejected alternative is
the stale discovery, the old path left standing and
read as truth through attempt after attempt until
someone establishes that what it holds is old and the
live thing no longer lives there.

Close-out is part of completion, by the same form: the
lane that completes the work a work item carries closes
that item in the same act that completes the work — the
close-out rides the completion act, as cleanup rides
the landing act. An item found standing open past its
work's verified completion is a close-out defect of the
owning lane, cured by that lane on detection. The
sweep's idle measure catching one is the backstop,
never the mechanism of record: an estate its lanes
close out as they finish gives that measure nothing
finished to mistake for idleness.

## Gates

A gate scopes to the change: a lane's gate runs the tests
for its delta's affected modules — the gate tool's
change-aware selection, widened to every surface sharing
a changed contract — and never the full suite as a
requirement. Lanes fan in as union trees, and where a full
run is owed it happens once, on the union tree.

Gate work shards across the available parallel capacity:
independent gates run concurrently on separate venues,
and within a gate the parts that can run in parallel do —
across venues first, workers second. Serial is allowed
only for a named, recorded shared-state dependency.
No-venue: the capacity is the local machine's own
parallelism, and the same scoping binds.

Union once, gate once: when several deltas are
landing-bound and their pre-states are measured — each
delta's tree hash-verified into the union, disjoint files
blob-identical — form the one union and run the one gate
on it. Formation hash-verification stays; per-delta gates
remain only for deltas whose pre-state is not yet known.
The union is also the dispatch default: work standing in
a gate queue is dispatched as one union fire by the
dispatcher itself, and the fire's record names its
constituents — per-item gate queues are abolished.

Promotions hold to declared standing verifications:
where a programme's contract declares a standing
verification on a cadence — a census of its deployed
face, a periodic audit — a promotion closes only while
that verification stands inside its cadence. A promotion
closed over a stale or never-run verification is a gate
failure, and the promotion record names the
verification's state as its ground, never as a caveat
beside a closure. Where a programme's product answers
to a client or an owner whose rulings set standing
bars, a ruling enters the programme's preference record
in the act that hears it; a ruling carried only in
conversation is unrecorded, binds no later run, and its
rediscovery by violation is a defect of the seat that
heard it and did not record it.

A full run is a proof instrument, not a landing gate:
where one is owed it runs last, and even it may skip
areas the delta does not touch; a proof whose subject is
a tree-wide condition keeps its full run over its
subject's own surfaces. A full run runs only on the
owner's explicit consent, and under exactly one
conditional: the proof's subject is itself a tree-wide
condition. Every other gate is change-aware scoped to
the delta's affected modules, whatever the delta's size
or the tree's status; a gate template whose default is a
full run is a defect of the template, not of the lane
that fired it.

Landings gate on compilation: a landing proceeds on the
tree building; test and end-to-end runs execute in
parallel, report after, and their defects land as
follow-up fixes. Waiting on a test run to land is a
scheduling defect.

Markdown carries no gate beyond the scanners that read
it: a markdown step lands on scanner-clean — or on
nothing, where no scanner reads the file — and never
queues behind test runs or gate draws.

A gate job runs its scoped check once. A second run
happens only as a re-proof: once, inside the same fire,
on a red verdict — never as a standing double run, whose
measured catch rate is zero. The verdict the record
carries is the fire's single run, or the re-proof's where
one ran.

Fires dispatch only over the runner's authorized routes,
and every fire's record carries its outcome class:
`manifest` (the job's own declaration failed validation
before transport), `transport`, `launch`,
`dispatch-blocked` (no route could fire it), `ran-red`,
`ran-green`. The manifest is validated before transport,
so a malformed job dies at the cheapest phase and is
priced there. A fire that produced no verdict is read
from its class, never retried blind: an identical re-fire
is the defect class the standing forms already name.
Dispatching around the runner — a bare direct execution
of the job's payload — is the anti-form: it produces no
record, no class, and no verdict the supervision measure
can read.

These disciplines bind where there is no plan file,
through the planless form's own instruments. On a defect
register, the row's staffing and formation fields carry
the formation bound and the union form, its gate and
resolution fields carry the fire's accounting, and its
closed rows are the priced history the next estimate
reads. In a goal file's standing execution form, the
recurring-defect classes carry the same disciplines as
standing dispositions with instance counts, and the
supervision measure verifies what the shared records can
see. A plan gate's formation check has no planless
reach; its contract twin — the grouping act at staffing
and the standing form itself — is the carrier in both
planless forms, and the record names that asymmetry.
Wall-clock counters read the home repo's landing
records; another form's phase accounting stands in its
own records until a record family covers it.

Scanner and guard findings are cured at detection,
never carried as debt. A finding blocks the work that
carries it and is cured in place; it is never recorded
at a measured face and passed there. A register form
that passes a finding at its recorded face (an
exact-count allowance, a shrink-only baseline) converts
the finding into standing debt and is a defect of the
register's form, cured by retiring the form, not by
lowering the face. A scanner's declared data states
population, vocabulary, and form (what counts as an
instance of the class); it never states a measured
instance excused. A specimen a test feeds its subject
is carried as data the test reads, outside the scanned
population, never as a registered excess standing in
it.

The tracked surface a repo publishes is the whole
surface every sanitation contract governs: tracked
contents first, with commit messages and untracked
state as additional surfaces, never the scope. The
tracked-code class — content specific enough to
fingerprint a programme's live work, public vocabulary
convicting in combination — stands on two surfaces.
The landing surface is a gate leg keyed on provisioned
programme contract tokens (env prefixes, input names,
state homes: specific strings, never public words),
provisioned untracked per repo beside the denylist,
convicting at landing. The detection surface is a
census population over tracked files keyed on
programme-term and specimen-shape combinations, its
findings escalating for classification, so foreign
content standing in a tree is found by the census
rather than by a reader. A leg that reads only part of
the surface names its exclusion in the leg's name and
its contract text; no leg's clean result is a
whole-surface verdict, and a clean literal leg read as
a clean tree is the substitution this unit bars.

## Venue use

Apparatus: the venue fleet. These rules bind where work
is dispatched to shared or leased machines; elsewhere
they bind vacuously under the front matter's
declaration.

Sessions are shared computers, not queues: another
program holding a session is never a reason for a gate
to wait. Draws co-run on live sessions, sized down to
measured headroom (cores, memory); ports are
single-occupancy and stay distinct per lane; a measurably
starved draw is reported as a sizing fact, never silently
re-queued. No-venue: there are no shared sessions and no
draws; work runs locally and this rule binds vacuously.

Work on a reduced-capability venue tier states its
justification where it reports status — unprompted, at the
point of choice; when a full-capability session is up, the
justification names why it was not used. No justification
that survives stating means the work moves to the
full-capability tier instead. No-venue: the local machine
offers no tier choice, and nothing is owed.

A venue's finite capacities — its pid and thread budget,
its concurrent connections, its sessions — are declared
in its definition, not discovered at runtime. A consumer
that cannot state its footprint against the declared
budget is not ready to fire on a shared venue.

Sizing counts every pool the job brings: its declared
workers and the thread pools its libraries create at
startup, capped in the job's environment where the
venue's declared budget requires it — a pool sized to
the host's core count alone is not sized. The claim is
stated in countable terms: workers × (the library base
at its stamped caps + the per-connection pools at their
stamped thread counts) + a controller and subprocess
allowance; the stamped counts are the ones the job's
environment and its own factories actually apply. A
consumer whose startup claim is a large fraction of a
shared venue's budget is a defect in the consumer: the
claim is measured by census of the holding process and
cured at the consumer — engine pool caps or the suite's
own executor sizing — before any rise of the venue's
declared budget is entertained. Process sharding
multiplies a per-process claim rather than dividing
it; machine sharding divides the container count, not
the claim.

Admission is arithmetic, not discovery: before dispatch
the venue sums the declared footprints of the work it
would hold against its declared budget, and work that
does not fit waits. A table found full mid-run is an
admission defect — saturation by co-tenants inside their
envelopes is the admission's failure, not a tenant's.

Dispatch routes by the measured curve: a venue's
concurrency cap for gate-class work is set from its
measured contention curve — gate-class work routes to a
venue up to its measured knee, with headroom, and work
beyond the cap spills to the next venue under the
load-aware rule. Admission decides whether work fits a
venue's declared budget; the cap routes the class
across venues. The curves and their knees are untracked
bindings per fleet, held with the venue definitions:
the spec carries the form, never a machine's name or a
measured value.

Venue state is classified on a generic contract, the same
for every venue kind: idle, advancing, saturated, wedged.
Sampled CPU-time progression and pids against the
declared budget are its instruments. The classification
actuates: a wedged run is reaped at its timeout and
killed on frozen evidence, the evidence going to the
owning lane; dispatch holds at saturation; idle capacity
is surfaced to staffing. Diagnosis is the runner's,
automatic.

A job is schedulable only in its declared form — the
job-form contract. Before dispatch the job's manifest
declares its footprint in the countable terms above,
its memory and pid claims, its wall-time, its payload
partitioning verdict, and its progress contract. A job
with no declaration, or a declaration the venue cannot
check, is refused at preflight; where a default exists
the venue injects it at admission and stamps the record
with the basis. A subprocess or job form carrying no
timeout is not a form. Legacy forms that predate the
contract are frozen in a closed allow-list that only
shrinks; a new job takes no entry on it. No-venue: the
declaration is the local job's own header, checked by
the same preflight against the local machine's budget.

A properly formed job runs at most 45–60 minutes. A job
whose declared wall-time exceeds that ceiling
decomposes into checkpointed steps of at most the
ceiling each, resumable from the last committed step,
or carries a named long-duration justification in its
header. The progress contract binds at every duration:
a heartbeat, a monotonic progress counter committed
with the effects it counts, a terminal record, and the
declared outputs pulled at cadence during the run, with
progress checkpoints landing at least every supervision
interval. Liveness alone is not progress: a heartbeat
that advances while the counter stands still is a
wedged run, and a stale record over an advancing
counter is a collector defect, never a kill.

A venue refuses a re-fire whose identity matches a
convicted failure. A run's identity is its fingerprint:
a hash over the job's name, its payload hash, its
normalized arguments, its input-manifest hash, and its
interpreter and environment hash — venue, caller,
timestamps, and run identifiers excluded.
Near-identity counts in two tiers: a payload differing
only in formatting, comments, or whitespace is the same
run; a changed payload failing with the same failure
signature (error class, failing identifiers, and the
setup-versus-assertion class) counts toward the same
conviction at a higher threshold. Only executed failures
convict: a fire that died before execution — in
transport, dispatch, or admission — carries no verdict
against the code and counts toward the venue or channel
breaker instead. Conviction thresholds are configuration
values with defaults: two consecutive executed failures
with the same failure signature, three executed failures
in total for one fingerprint, or aggregate venue
wall-time on one fingerprint reaching three times its
declared single-run duration. A re-proof inside one
fire is part of that fire and never counts as a re-fire.

A refusal is a circuit breaker, not a ban. It unlocks
immediately on evidence of material change: the
fingerprint changes; the job's header names an
inter-fire change addressing the failure signature; or
one half-open probe fires under changed conditions — a
new lease generation or session, a different venue, a
fresh venue classification of advancing or idle after
saturation has cleared, or a reduced-scope probe form.
Where no change evidence exists, the pure time fallback
is one hour, one job-length bound. An explicit override
with a reason and an expiry is journaled and counted,
never silent and never renewed without a new reason. On
conviction the diagnosis obligation attaches: the
refusing record names the failure signature as the
code's defect, and the owning lane's next act is
diagnosis and cure, not a re-fire request.

An unknown run state is a state with a deadline, never
a parking place. Detection starts a clock stamped on
the record: one supervision interval of stamp-and-spare
with an active re-probe (process alive, counter moved,
output grown), then a decision on the best evidence
standing — write off and re-fire under changed
conditions, or extend once with a new explicit
deadline. An item may spend at most two such windows
unknown in its life; past that it is written off to a
dead-letter list for review off the critical path, and
no lane waits on the review.

A run whose evidence has not advanced past its
venue's interval is written off, not waited on. The
predicate is evidence due and not advanced: the
interval runs from the last point at which the run's
channel was due to produce evidence, so a run inside
its own production interval is never written off. The
interval is priced by venue character: one supervision
interval on an ephemeral session venue, whose frozen
channel is terminal in practice; two supervision
intervals on a persistent local machine, whose sleep,
wake, and tunnel faces clear inside one interval
without the job being churned — and a write-off there
makes no claim about the host, whose state is read
fresh when it returns. On write-off the record
terminalizes as written-off — no verdict is read from
it in either direction — its live-attempt slot frees,
and the job re-fires fresh on a venue that validates
live at that moment, an idle one preferred. The same
interval binds waits: a collection, product, or
verification wait bound to a venue that is not
answering writes off on the interval of the venue it
waits on, and the job re-runs fresh rather than the
wait holding its campaign. Progress is evidence
advance, never age: a run whose evidence advances
inside its interval is never written off, however long
it runs. A write-off disposes of the wait, never the
work — the work re-fires; nothing is abandoned by
being written off.

A timeout reaps. At expiry the runner allows a short
grace, then kills the whole process tree, and the
reaper — not the job — issues the verdict, with the
last progress counter attached. A timeout with no
verdict inside one supervision interval is a defect of
the runner. Per-job pid caps, stamped from the venue's
envelope with a system reserve held outside every
program budget, cap one tenant's consumption: a runaway
fails its own calls at its cap.

Placement is never by habit or by pin. The placer
samples two eligible sessions and places on the less
loaded, with a soft per-tree spread cap; scanning every
session for the global least load is a refused form. A
pin is an expiring exception recorded
on the job's header with its reason, never a default
and never a queue: a bind refusal, a saturated session,
or a queue on the named session fails over in the same
movement to the next live session that validates.

Proof is proportional to the change (Gates). Results
are cached by content hash over declared inputs, so
unchanged work is never re-executed; a smoke subset
runs first and the wider selection expands only on
failure or low confidence; corpus and equivalence
claims verify on a drawn sample sized to the claim,
with the confidence and tolerance pair stated in the
proof record, and any sample failure escalates to full
verification. The full run is a scheduled backstop off
the critical path, not a gate.

A transfer moves in parts sized under its channel's
measured single-file ceiling, each part independently
retryable and resumable, with a manifest and per-part
checksums verified at assembly. Each attempt's bound is
drawn from the operation's remaining budget; retries
run at one layer only, under a capped exponential
backoff with jitter and an operation-level retry
budget; and a circuit breaker per channel stops
attempts into a wedged channel — no blind retry, and no
whole-payload restart where a part retry serves.

Operational decisions at a venue carry the two-word
vocabulary. A HARD STOP names an act on the hard-stop
floor, the specific authority it requires, and why no
reversible variant exists. Everything else is a SOFT
PAUSE: the work proceeds on its reversible variant or
on other lanes, and the paused item carries a decision
deadline with a pre-authorized default that executes on
silence. The
recurring operational classes are pre-authorized in the
supervision registry, each with its deadline and its
default: re-firing under changed conditions, reassigning
a lane, expanding a proof, ordering a landing, writing
off an unknown run at its deadline, and using a
journaled override. A decision once registered is
re-opened only on named new evidence or at its review
date; supervision checks execution against decisions,
it does not re-litigate them. Sequencing and landing
order are SOFT by default and escalate only on a named
per-item dependency.

## Status vocabulary

A status report is grouped, never a bare code: it carries
exactly the groups its state selects, one line per group,
a group with nothing to report omitted and never filled
with a placeholder. The done group names the work items
flipped since the last report wherever work items exist;
summary-form done is legitimate only at the two closing
states. Completion words are measured words: in a
checkpoint or a report, "complete" is reserved for
landed-on-main, and a built-but-unlanded item is stated
"built, unlanded" — the unlanded gap class reads the
record on exactly this vocabulary. Work running past an
hour while its thread stays active states itself under
stalling.

The per-state forms:

- Working and Continue carry the full set: done; ongoing;
  computed locally while a full-capacity venue is up;
  serial work that should be parallel; stalling, and why,
  and what would speed it up; duplicate-intent
  consolidation; docs state.
- Blocked-owner and Blocked-hard carry done-so-far plus
  the blocker: the blocked item, why, the exact clearing
  act, and whose it is.
- Review carries done with its gate evidence, docs state,
  and what awaits the decision.
- Done carries done, docs state, and the tail — one line
  per item with its owner: self (closeout the thread
  clears itself) or owner-decision (offered follow-ups
  awaiting accept, reject, or modify).
- Closed carries done as one summary line plus docs state.
- Parked carries done-so-far, why parked, and what resumes
  it.

The thread states are eight. Working: a work item is in
progress. Done: all work items done, with closeout or a
tail remaining. Closed: closeout landed and the tail
empty — a closed report carrying a tail item is a
contradiction. Parked: deliberately paused by
instruction; it never reads as stalling. Blocked-owner:
the critical path sits in blocked work only the owner can
clear. Blocked-hard: the critical path sits in blocked
work a hard stop clears. Review: finished work presented
for accept, reject, or modify. Continue: agent-clearable
work remains and proceeds without a go.

The item kinds are three. A defect is a diagnosed defect
in built work, implemented without approval once
diagnosed. A follow-up is a post-plan improvement — held
at the owner's tap, built in a worktree — or a defect-fix
suggestion, which merges on a green gate. A question is a
decision handed to the owner.

A signal matches exactly or not at all; absence of a
signal never reads as completion; an unrecognized status
escalates to judgment rather than being guessed. A thread
with work outstanding and no signal on record gets a
status request, and repeats require new knowledge, never
just elapsed time. An offer exists only as a posted item:
a follow-up, improvement, or consolidation proposed in
prose alone does not exist, and a prose-only offer is a
reporting defect.

A lane's stop is a claim, read from its stated cause. A
stop whose stated cause matches a ruled agent-clearable
class is void as a stop: the supervising sweep applies
the class's standing disposition in the same pass that
detects the stop, and the stop never becomes an owner
item. The class register is closed: a class enters it
only by an owner ruling, recorded with its matching
form, its disposition, and its proof. The register
itself is deployment data, held beside the supervising
machinery in the form this text fixes. The
ruled dispositions are the standing forms — an
execution-risk flag re-routes its flagged output in the
same movement and the lane continues; an agent-clearable
wait clears within the original approved scope; a missed
progress interval on a seat-held line is re-homed to a
process in the same movement. Actuation requires a
positive exact match of the stated cause against a
register form; an unrecognized cause surfaces and is
never actuated on a guess. The hard-stop register bounds
the mechanism absolutely: a stated cause naming a
hard-stop class is refused before any class match is
attempted, so no actuation path exists from an
owner-class stop. Every actuation carries its proof —
the lane's next conforming progress record naming the
disposition's effect — and an unmet proof escalates; it
never retries silently, and never converts the stop into
an owner item.

## The record never verifies itself

An owner-block claim is verified against owner traffic
and the hard-stop register only. The claiming lane's own
records — its status records, its checkpoints, and every
cadence copy of them — are the claim restating itself
and carry no evidentiary weight. The default verdict
on an owner-block claim
is false: it is true only when it cites the owner's
actual message, identified by thread and time, and that
citation verifies against owner traffic the system
holds, or when it names a hard-stop-floor act that
exists. An uncited or unverifiable claim is void on
detection: the lane resumes under standing authorization
in the same pass, the frozen interval is priced and
recorded as a defect against the stamping seat, and the
voiding is never posed to the owner as a question nor
left standing as true pending review. A stop's state
string parses by exact match against the canonical
status vocabulary; a near-miss string is an unrecognized
signal that escalates to judgment, never a guess toward
an owner block, and an absent or corrupt signal never
reads as one. A struck classification restated as
present-tense fact in derived or standing context is the
same void claim, not corroboration, and is struck or
flagged in the same pass that voids the claim.

## Handler freshness

Apparatus: a handler registry and its reconciler. These
rules bind where a deployment keeps such a registry;
elsewhere they bind vacuously under the front matter's
declaration.

A handler registry's rows carry a served currency
verdict, composed by the one component that holds every
truth source — the reconciler — and consumed by surfaces
without derivation. The verdict set is fixed: `current`,
`stale`, `dead-binding`, `unresolvable`,
`retired-with-cause`. Composition reads only named
sources: the live chat census, the bindings registry,
the seat-truth owners files, and the handler's own
postings; run-record caller attribution is corroboration
only — it can support a verdict when its resolution
agrees with the binding, and its absence never marks a
handler stale or dead. A verdict older than two
reconcile cycles renders `stale` regardless of content;
evidence windows are short for program seats and long
for lanes. A handler no source covers is
`unresolvable`, never interpolated.

Residue — bindings and owners rows naming deleted or
superseded seats — leaves by a recorded disposition,
never a guess: each row is retired with a cause from
the fixed vocabulary (`seat-deleted`, `superseded-by
<handle>`, `lane-dissolved`), the cause carried verbatim
in the served record thereafter, and the reconciler
reports the row resolved, not drift. A row whose cause
cannot be stated from the record stays `unresolvable`
and is named once, with its evidence.

## State is measured from records

No thread posts a status, and none is asked for one:
every program's state is computed from its records
alone — staleness is computed, never requested.

The record sources, one per question. Topics come from
the registry's program declarations plus the armed
work-record entries — a topic with no armed entries has
no live work. Liveness and completion come from todo
statuses, checkpoint stamps, and worktree presence: a
program is complete only when its armed entries are
terminal and no worktree stands unlanded. Blocked
claims come from blocked todos: the todo's status is
`blocked`, its basis is in its body, and its citation
is a body line naming the owner's message thread and
the time — a claim without one is unverified, never a
state. Owner-waiting declarations come from the
work-record goal store, where they stand as a sticky
field. Armed work with no record advance is unsupervised
work, measured from the records, not from any post
naming the todo. The plan-frontier shortfall is measured
from the declared fan-out against the actual in-flight
set.

The surfaces that read records alone are the sends
ledger — the steers and escalations the sweep sends —
and the staffing rows the measure serves.

A programme declares an instrument to generic
machinery the way a caller registers: a declaration
in the machinery's state home, untracked, keyed by
the programme's slug, carrying references — the
paths to the instrument's state and heartbeat — and
never copies of the instrument or its payload. The
machinery reads declarations at run time and emits
its measures keyed by slug; tracked machinery names
no programme, and a programme-specific leg baked
into generic machinery is foreign content in code
form. A baked-in leg is removed only after its
declared form lands and verifies, so no measure has
a gap between the two forms.

## Surface structure

Items and elements are separated by structure, never by
characters and never by where a line happens to wrap.
A surface never joins items into one dot-separated
string: each item gets its own row, or the surface
compacts to a summary — a count, tap to expand. A space
is not a valid separator either. Wrapping behaviour is
consistent across surfaces of a kind. A summary never
repeats its title: title and summary are separate
elements on a row, and the summary carries what the
title does not say.

## Hard-stop floor

**Inline class — the floor is not declarable.** Permission
cards, scope expansions, logins, external sends,
purchases, sensitive form submits, real-calendar writes,
and schedule changes never auto-apply in any presence. No
declarable rule may name one — such a rule is refused at
posting; their only rule-side form is a shadow proposal;
and approve-once, deny, and push are never rule-eligible.

A permission card is a registered hard-stop wait class,
and a lane a card blocks posts its own wait for it. A card
that blocks no watching lane has no self-poster under this
shape — a named, open residue, not a silent gap.

## Auto-rules

Apparatus: the deployment's auto-rule engine. These
rules bind where such an engine evaluates records into
acts; elsewhere they bind vacuously under the front
matter's declaration.

**Shadow-first discipline.** Any action may be promoted to
an automatic rule by a deliberate promotion act, and every
such promotion lands in shadow — evaluated and reported,
never fired — the one exception being the approval of a
wait, which lands active. The seed patterns below start in
shadow together.

The seed patterns (the evaluated rule records themselves
stay engine data):

- A defect item clears when its subject reaches a terminal
  state.
- A stale record draws a record-gap row.
- A performance clearance is served as for-information,
  not as a decision.
- Work that reads done while its trees stand unlanded is
  reported against the tree, not taken.
- Work done on a user-interface-surface handler
  dispatches a critic commission; the surface mark is a
  flag on the handler registration.
- A completion proposes a consolidation pass; the trigger
  reads the work record's derivation at evaluation time.

## Code and documentation patterns

No backward-compatibility shims and no barrel re-exports:
never create alias modules or forwarding functions when
moving code — update all call sites instead. Package init
files carry no re-exports (docstrings, version, and true
dynamic registries excepted); consumers import from the
leaf module.

Resource budgets are derived, never hardcoded: worker
counts and memory limits are sized from measured
availability on the machine the work runs on — host and
container-limit signals, with a safety fraction — by a
resource-derivation function, and hardcoded thread or
memory limits in library and pipeline code are
scanner-blocked. The derivation function's name is the
adopting repo's binding.

Settings are a modular registry under one environment
seam: providers register per domain or phase — no
monolithic configuration class; dotted paths map
deterministically to environment names; direct environment
access outside the seam module is scanner-banned;
secret-marked settings are stripped before anything is
persisted; precedence runs command-line over environment,
and stored configuration over defaults. The seam module
and provider paths are the adopting repo's binding.

One owner per recognizer or helper: a shared recognizer,
pattern, helper, or date/time derivation has exactly one
homed module per intent. A consumer that needs more of it
extends the home; it never defines a local copy, however
small the difference looks. Enforcement is shape-based at
the gate — the scanner knows the family-to-home map and
flags the local definition's shape wherever it appears —
and duplication is measured per family, with the census
of private copies trending to zero.

Every package README carries a Purpose section, a
Contracts list of bolded invariants, and a Deliberate gaps
list — neither as a table. It states intent rather than
specifics: counts, versions, and defaults live in the code
that owns them. It cites only paths that exist in the
repository, and it documents verified behavior — planned
work is recorded as a gap, never described as working. If
a section can be autogenerated, it is dropped.

Comments and docstrings default to none: prose earns its
place only by stating what the code cannot. Hard caps
apply per prose kind (module, function, comment block;
tighter for tests), exceedable only for a precondition the
type system cannot express; the caps' values are owned by
the bindings layer, and enforcement is by the prose-length
scanner. The same caps guard the frontend sources: in
script files the file-head comment is the module kind,
an interior block comment the function kind, and a run of
line comments the comment-block kind. Prose documents
intent, not execution, and serves six justifying
categories: a non-obvious invariant, a refusal semantic,
an ordering or atomicity constraint, a caller obligation,
a safety or integrity rule, an inexpressible
precondition. Never narration, measured figures, project
vocabulary, or a restated rule. Changing code does not
license growing its prose.

Fixture discipline: default unit tests are offline,
deterministic, and fast. There are no nondeterministic
tests: a test that flakes is changed or dropped, never
quarantined, never skipped into silence, and never
retried into green. A test whose verdict depends on when
it runs is nondeterministic in the same sense, full stop.
Time-anchored fixtures are the named class: a fixture's
dates are derived from the test's own stated premises,
never from the calendar the run happens to land on.
Tests fake their live and timing dependencies — no test
waits on a real clock, a real network, or a real external
state — and the determinism proof is repeated parallel
runs, green every time. Committed fixtures are sanitized,
minimal golden references. Data a production module
consumes is not a fixture and lives beside its owning
module in the package. Generated test outputs use
transient paths, never the repository tree.

Removed behavior takes its tests with it: when a
behavior is removed, the tests that tested it are
removed in the same act, and no test is added or kept
whose subject is proving the removed behavior's
absence. The absence is proven once, at the removal's
gate, on the removal's own evidence; it is not carried
as standing suite overhead, and a suite that grows by
an absence proof for every removal pays for every
removal forever. An absence-proving test outlives all
memory of the form it guards against: the form ceases
to exist, its scenario becomes impossible, and the
test's cost still recurs on every run.

Captured material generalizes at capture: a fixture,
seed, or example drawn from a live program's records
carries specimen programs, jobs, figures, and balances
from the moment it is written — renaming the caller while
keeping the program's shapes, or shifting its dates, is
not generalization. Tracked form holds only what a fresh
instance would hold; instance data lives in the
deployment's untracked overlay.

The platform carries one canonical synthetic fixture
persona: a fictional operator with its programs,
handlers, jobs, and venue records, rich enough to cover
every shape the tests and fixtures exercise. Tests,
fixtures, seeds, and examples draw only from the
persona. Project-specific handlers are deployment
bindings, held in the untracked binding layer; tracked
code carries the handler mechanism and the persona's
handlers only. Real workload data in a test or fixture
is a defect of the same class as real workload data in
code, and a shape the persona cannot express is a gap
in the persona, cured by extending it.

Tracked surfaces are register-required: where a tracked
tree holds a set of entries a loader or gate acts on, a
tracked register names every member with its class, and
a scanner checks the set against the register exactly,
in both directions — an unregistered member fails, and
a register entry with no member fails. What the machinery
writes is never tracked, and its write surfaces carry
ignore rules a scanner verifies by probe: an uncovered
write surface is a finding in itself. Instance data lives
in the deployment's untracked overlay, never in the
register, which carries ids and classes in generic form
only.

Scheduler job registration is declarative and
commit-free: a job is a declaration its loader reads,
never a tracked-tree commit, so creating a job changes
no tracked file. The tracked jobs set is a closed
enumeration of the generic system jobs; it does not grow
by job creation. Instance jobs are declared in the
untracked overlay beside the tracked set, and the loader
reads both. The register gate bounds the tracked set: a
tracked job outside the enumeration fails, and amending
the register never ratifies an instance entry into the
tracked set.

Test-tree mirroring: the test tree mirrors the source tree
package for package, so a test file sits at the same
relative path as the module it covers — one test file per
source module — and shared setup lives in a conftest at
the narrowest directory that needs it.

A status or lifecycle field on an executable record is
enforced, never decorative: the field's values stand in
a closed vocabulary declared beside the record's form,
the vocabulary is validated when the record set is
compiled, an undeclared value failing the build, and
the executing path reads the status before it acts —
a status the vocabulary marks non-executable (inert,
retired, terminal) returns no action and no matches.
A status field no executing path reads is a defect of
the record's form: the path enforces it, or the field
is removed.

A compiled pattern carries at least one positive leg:
a bound pattern whose legs are all negations or
exclusions can never match, and it is rejected when
the pattern set is compiled, not discovered at
evaluation. Absence is a property the index certifies
over its population; it is never authored as a
negation-only pattern standing in the set as if it
were a rule.

Sentence segmentation for sentence-scoped evaluation
is abbreviation-aware: a terminator closing a known
abbreviation (honorifics, corporate suffixes, month
and reference forms) or a single-letter initial does
not end a sentence. The abbreviation set is data,
carried beside the segmenter and extended as data;
a segmenter that ends sentences at abbreviation
periods shatters its evaluation units, and every
scope priced per sentence downstream inherits the
shattering.
