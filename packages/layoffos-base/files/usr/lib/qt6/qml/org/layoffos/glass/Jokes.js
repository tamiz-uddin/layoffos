.pragma library
// Layoff OS jokes for the lock screen, login screen, Plasma splash and
// logout screen. One place, so the tone stays the same everywhere.
//
// Humour levels (/etc/layoffos/layoffos.conf, [Personality] Humour):
//   full   every joke, animations and easter eggs
//   light  gentle one-liners only; errors use Plasma's own wording
//   off    no jokes: Plasma's own wording everywhere
//
// Rules for new lines: no real people, nothing that imitates a real HR, bank
// or login message, and nothing mean about the user.

const QUIPS = [
    "Severance package includes unlimited Arch updates.",
    "0 Slack pings waiting. Probably.",
    "Gone to touch grass. Kernel holding the fort.",
    "Golden Gate Dark: brighter future, darker glass.",
    "Your GPU is silently judging your open browser tabs.",
    "No standup at 9 AM. Sleep well, systemd.",
    "Productivity mode: admiring Liquid Glass in silence.",
    "System secured with Liquid Glass and mild sarcasm.",
    "Out of office. Back never. Ask the kernel instead.",
    "This screen has been locked for synergy reasons.",
    "Your calendar is empty. It looks good on you.",
    "Quarterly goals: nap, snack, pacman -Syu.",
    "All action items have been piped to /dev/null.",
    "Current sprint status: horizontal on the couch.",
    "Zero stakeholders were notified of this lock.",
    "Your desktop looks expensive. The meeting bill was zero."
];

// Kind lines for "light": no jokes about failure, bosses or money.
const LIGHT_QUIPS = [
    "Taking a short break.",
    "Back soon.",
    "Golden Gate Dark: brighter future, darker glass.",
    "Nothing urgent. Probably.",
    "Locked and cosy."
];

const FAILS = [
    "Nope! Even the coffee machine knows that's not it.",
    "401 Unauthorized: coffee level critically low.",
    "Access denied. Did Caps Lock stage a coup?",
    "Still wrong. Take a breath and blame Monday.",
    "Wrong again. The keyboard is laughing quietly.",
    "That password was laid off. Try the current one."
];

// When the failures keep coming, the lines calm down instead of piling on.
const MANY_FAILS = [
    "Take your time. The desk is not going anywhere.",
    "Slowly now. One key at a time."
];

function pick(list, seed) {
    if (!list || list.length === 0)
        return "";
    const n = (typeof seed === "number" && isFinite(seed)) ? seed : 0;
    return list[Math.abs(Math.floor(n)) % list.length];
}

// Lines that depend on the time and date. Returns [] for "off".
function timeQuips(level, now) {
    if (level !== "full")
        return [];
    const out = [];
    const h = now.getHours();
    const day = now.getDay(); // 0 Sunday
    const month = now.getMonth(); // 0 January
    const date = now.getDate();
    if (h >= 5 && h < 9)
        out.push("Early bird. No worm-related meetings today.");
    else if (h >= 9 && h < 10)
        out.push("9 AM. The stand-up you don't have.");
    else if (h >= 12 && h < 14)
        out.push("Lunch break. It lasts as long as you like now.");
    else if (h >= 17 && h < 19)
        out.push("5 PM. Nobody is asking for 'one quick thing'.");
    else if (h >= 23 || h < 4)
        out.push("It's late. Even the cron jobs are asleep.");
    if (day === 1)
        out.push("Monday, but make it optional.");
    else if (day === 3)
        out.push("Wednesday: peak midpoint of doing things your way.");
    else if (day === 5)
        out.push("Friday deploy? Not your problem anymore.");
    else if (day === 0 || day === 6)
        out.push("Weekend. Same as weekdays, but official.");
    if (date === 1)
        out.push("First of the month. No timesheets were harmed.");
    if (month === 0 && date <= 3)
        out.push("New year, same zero meetings.");
    if (month === 11 && date >= 24 && date <= 31)
        out.push("Holiday mode: the kernel has taken leave too.");
    if (month === 3 && date === 1)
        out.push("April 1st: your manager called. Kidding.");
    return out;
}

// Pool for the rotating line on the lock and login screens.
function quips(level, now, days) {
    if (level === "off")
        return [];
    if (level === "light")
        return LIGHT_QUIPS.slice();
    const out = QUIPS.concat(timeQuips(level, now));
    if (days >= 0)
        out.push(days === 1 ? "Days without a meeting: 1. A great start."
                            : "Days without a meeting: " + days + ".");
    return out;
}

// Login screen.
const STATUSES = [
    "Status: on permanent PTO",
    "Status: out of office, indefinitely",
    "Status: available, but not for meetings",
    "Status: reorganised into the couch",
    "Status: busy doing nothing, very well",
    "Status: thriving without Jira",
    "Status: compiling espresso"
];

function badge(level, where, seed) {
    if (level === "off")
        return "";
    if (level === "light")
        return "LAYOFF OS";
    // Login: a different office status at every visit.
    return where === "login" ? pick(STATUSES, seed || 0).toUpperCase() : "LAYOFF OS · OUT OF OFFICE";
}

function idleHint(level, where) {
    if (level === "full")
        return where === "login" ? "Press any key · 0 standups scheduled"
                                 : "Move the mouse or press any key · 0 meetings waiting";
    return where === "login" ? "Press any key" : "Move the mouse or press any key";
}

// count: failures so far in this lock (1 for the first).
function failMessage(level, count, stock) {
    if (level !== "full")
        return stock;
    const c = (typeof count === "number" && count > 0) ? Math.floor(count) : 1;
    if (c > FAILS.length)
        return pick(MANY_FAILS, c);
    return FAILS[(c - 1) % FAILS.length];
}

function capsLock(level, stock) {
    return level === "full" ? "CAPS LOCK IS ON. No need to yell at your kernel." : stock;
}

function greeting(level, name, days, now) {
    if (level === "off" || !name)
        return "";
    const trimmed = String(name).trim();
    if (!trimmed)
        return "";
    const first = trimmed.split(/\s+/)[0];
    const h = now.getHours();
    const hello = h < 12 ? "Good morning" : (h < 18 ? "Good afternoon" : "Good evening");
    if (level === "light")
        return hello + ", " + first + ".";
    if (days > 1)
        return "Welcome back, " + first + ". Out of office for " + days + " days and thriving.";
    return "Welcome back, " + first + ". No meetings since you left.";
}

// Plasma splash, one line per stage (ksplash stages 1 to 6).
function splashLines(level) {
    if (level === "off")
        return ["Starting Plasma", "Starting Plasma", "Loading the desktop", "Loading the desktop", "Almost ready", "Ready"];
    if (level === "light")
        return ["Good to see you", "Getting things ready", "Loading the desktop", "Arranging the dock", "Almost there", "Welcome"];
    return [
        "Clocking in... just kidding",
        "Unpacking the desk you get to keep",
        "Polishing the Liquid Glass",
        "Declining calendar invites",
        "Hiding the stapler from IT",
        "Welcome to your out-of-office"
    ];
}

// Logout screen: a line above Plasma's own buttons.
const LOGOUT = [
    "Clocking out for the day?",
    "Leaving early? Nobody is counting.",
    "Shut down, sleep or log out. All count as self-care.",
    "Before you go: nobody needs a status update.",
    "The kernel will cover for you.",
    "Logging out with zero unread pings.",
    "Go enjoy the real world. Resolution is okay out there."
];

function logoutLine(level, seed) {
    if (level === "off")
        return "";
    if (level === "light")
        return "See you soon.";
    return pick(LOGOUT, seed);
}

// Easter egg on the lock screen badge.
function confettiLine() {
    return "Severance approved. Enjoy the confetti.";
}
