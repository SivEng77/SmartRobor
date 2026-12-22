import { useState } from 'react';

// Static class maps are required because Tailwind scans literal class names at build time.
const ACCENT_THEMES = {
  indigo: {
    label: 'Indigo',
    swatch: 'bg-indigo-600',
    badge: 'bg-indigo-100 text-indigo-800 border-indigo-200',
    button: 'bg-indigo-600 hover:bg-indigo-700 focus-visible:outline-indigo-500',
    bar: 'bg-indigo-600',
    ring: 'ring-indigo-500',
  },
  emerald: {
    label: 'Emerald',
    swatch: 'bg-emerald-600',
    badge: 'bg-emerald-100 text-emerald-800 border-emerald-200',
    button: 'bg-emerald-600 hover:bg-emerald-700 focus-visible:outline-emerald-500',
    bar: 'bg-emerald-600',
    ring: 'ring-emerald-500',
  },
  amber: {
    label: 'Amber',
    swatch: 'bg-amber-500',
    badge: 'bg-amber-100 text-amber-900 border-amber-200',
    button: 'bg-amber-500 hover:bg-amber-600 focus-visible:outline-amber-500',
    bar: 'bg-amber-500',
    ring: 'ring-amber-500',
  },
  rose: {
    label: 'Rose',
    swatch: 'bg-rose-600',
    badge: 'bg-rose-100 text-rose-800 border-rose-200',
    button: 'bg-rose-600 hover:bg-rose-700 focus-visible:outline-rose-500',
    bar: 'bg-rose-600',
    ring: 'ring-rose-500',
  },
};

const MAX_COUNT = 10;

function App() {
  const [count, setCount] = useState(3);
  const [accentKey, setAccentKey] = useState('indigo');
  const [isDark, setIsDark] = useState(false);
  const [noteInput, setNoteInput] = useState('');
  const [notes, setNotes] = useState([
    { id: 1, text: 'Tailwind v4 @tailwindcss/vite plugin loaded' },
    { id: 2, text: 'Responsive grid, shadows, hover & focus-visible rings ready' },
  ]);

  const accent = ACCENT_THEMES[accentKey];
  // Clamp percentage so rapid clicks never push the progress bar outside 0-100%.
  const progressPercent = Math.min(100, Math.max(0, (count / MAX_COUNT) * 100));

  function handleAddNote(event) {
    event.preventDefault();
    const trimmed = noteInput.trim();
    // Ignore blank submissions so accidental Enter presses do not add empty items.
    if (!trimmed) return;
    setNotes((prev) => [{ id: Date.now(), text: trimmed }, ...prev]);
    setNoteInput('');
  }

  return (
    <div
      className={`min-h-screen transition-colors duration-200 ${
        isDark ? 'bg-slate-950 text-slate-100' : 'bg-slate-50 text-slate-900'
      }`}
    >
      <main className="mx-auto flex max-w-5xl flex-col gap-8 px-4 py-10 sm:px-6 lg:px-8">
        {/* Header & Theme Toggle */}
        <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div className="space-y-2">
            <span
              className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-semibold ${accent.badge}`}
            >
              <span className="relative flex size-2">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-current opacity-75" />
                <span className="relative inline-flex size-2 rounded-full bg-current" />
              </span>
              Tailwind CSS v4 + React + Vite
            </span>
            <h1 className="bg-linear-to-r from-indigo-500 via-sky-500 to-emerald-500 bg-clip-text text-3xl font-extrabold tracking-tight text-transparent sm:text-4xl">
              Tailwind UI Style Test
            </h1>
            <p className={isDark ? 'text-slate-400' : 'text-slate-600'}>
              Quick playground to verify layout, colors, responsive breakpoints, and interactive states.
            </p>
          </div>

          <button
            type="button"
            onClick={() => setIsDark((prev) => !prev)}
            aria-pressed={isDark}
            className={`self-start rounded-xl border px-4 py-2 text-sm font-medium shadow-xs transition hover:cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 sm:self-auto ${
              isDark
                ? 'border-slate-700 bg-slate-900 text-slate-100 hover:bg-slate-800 focus-visible:outline-slate-400'
                : 'border-slate-200 bg-white text-slate-800 hover:bg-slate-100 focus-visible:outline-slate-500'
            }`}
          >
            {isDark ? 'Switch to Light' : 'Switch to Dark'}
          </button>
        </header>

        {/* Responsive Feature Cards */}
        <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {/* Card 1: Counter & Progress */}
          <article
            className={`flex flex-col justify-between gap-4 rounded-2xl border p-6 shadow-sm ${
              isDark ? 'border-slate-800 bg-slate-900' : 'border-slate-200 bg-white'
            }`}
          >
            <div className="space-y-1">
              <h2 className="text-lg font-semibold">Interactive Counter</h2>
              <p className={`text-sm ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>
                Tests buttons, disabled states, transitions, and progress width.
              </p>
            </div>

            <div className="space-y-3">
              <div className="flex items-baseline justify-between">
                <span className="text-3xl font-bold tabular-nums">{count}</span>
                <span className={`text-xs font-medium ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>
                  / {MAX_COUNT} max
                </span>
              </div>

              <div
                className={`h-2.5 w-full overflow-hidden rounded-full ${
                  isDark ? 'bg-slate-800' : 'bg-slate-200'
                }`}
              >
                <div
                  className={`h-full rounded-full transition-all duration-300 ${accent.bar}`}
                  style={{ width: `${progressPercent}%` }}
                />
              </div>

              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={count <= 0}
                  onClick={() => setCount((c) => Math.max(0, c - 1))}
                  className={`flex-1 rounded-lg border px-3 py-2 text-sm font-medium transition hover:cursor-pointer disabled:cursor-not-allowed disabled:opacity-40 ${
                    isDark
                      ? 'border-slate-700 bg-slate-800 hover:bg-slate-700'
                      : 'border-slate-300 bg-slate-50 hover:bg-slate-100'
                  }`}
                >
                  -1
                </button>
                <button
                  type="button"
                  disabled={count >= MAX_COUNT}
                  onClick={() => setCount((c) => Math.min(MAX_COUNT, c + 1))}
                  className={`flex-1 rounded-lg px-3 py-2 text-sm font-medium text-white transition hover:cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 disabled:cursor-not-allowed disabled:opacity-40 ${accent.button}`}
                >
                  +1
                </button>
                <button
                  type="button"
                  onClick={() => setCount(0)}
                  className={`rounded-lg border px-3 py-2 text-sm font-medium transition hover:cursor-pointer ${
                    isDark
                      ? 'border-slate-700 text-slate-300 hover:bg-slate-800'
                      : 'border-slate-300 text-slate-600 hover:bg-slate-100'
                  }`}
                >
                  Reset
                </button>
              </div>
            </div>
          </article>

          {/* Card 2: Accent Swatches */}
          <article
            className={`flex flex-col justify-between gap-4 rounded-2xl border p-6 shadow-sm ${
              isDark ? 'border-slate-800 bg-slate-900' : 'border-slate-200 bg-white'
            }`}
          >
            <div className="space-y-1">
              <h2 className="text-lg font-semibold">Accent Palette</h2>
              <p className={`text-sm ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>
                Pick a color to verify utility tokens and active rings.
              </p>
            </div>

            <div className="grid grid-cols-2 gap-2.5">
              {Object.entries(ACCENT_THEMES).map(([key, theme]) => {
                const isSelected = key === accentKey;
                return (
                  <button
                    key={key}
                    type="button"
                    onClick={() => setAccentKey(key)}
                    aria-pressed={isSelected}
                    className={`flex items-center gap-2.5 rounded-xl border px-3 py-2.5 text-sm font-medium transition hover:cursor-pointer ${
                      isSelected ? `ring-2 ring-offset-2 ${theme.ring}` : ''
                    } ${
                      isDark
                        ? 'border-slate-700 bg-slate-800/80 ring-offset-slate-900 hover:bg-slate-800'
                        : 'border-slate-200 bg-slate-50 ring-offset-white hover:bg-slate-100'
                    }`}
                  >
                    <span className={`size-4 rounded-full ${theme.swatch}`} />
                    <span>{theme.label}</span>
                  </button>
                );
              })}
            </div>
          </article>

          {/* Card 3: Responsive Breakpoint Check */}
          <article
            className={`flex flex-col justify-between gap-4 rounded-2xl border p-6 shadow-sm sm:col-span-2 lg:col-span-1 ${
              isDark ? 'border-slate-800 bg-slate-900' : 'border-slate-200 bg-white'
            }`}
          >
            <div className="space-y-1">
              <h2 className="text-lg font-semibold">Responsive Check</h2>
              <p className={`text-sm ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>
                Resize the browser window to verify breakpoint classes.
              </p>
            </div>

            <div className="space-y-3">
              <div
                className={`flex items-center justify-between rounded-xl border px-4 py-3 ${
                  isDark ? 'border-slate-800 bg-slate-950' : 'border-slate-200 bg-slate-50'
                }`}
              >
                <span className="text-sm font-medium">Current viewport</span>
                <span className={`rounded-md border px-2.5 py-0.5 text-xs font-bold ${accent.badge}`}>
                  <span className="sm:hidden">XS (&lt;640px)</span>
                  <span className="hidden sm:inline md:hidden">SM (≥640px)</span>
                  <span className="hidden md:inline lg:hidden">MD (≥768px)</span>
                  <span className="hidden lg:inline xl:hidden">LG (≥1024px)</span>
                  <span className="hidden xl:inline">XL (≥1280px)</span>
                </span>
              </div>

              <div className="flex flex-wrap gap-2 text-xs">
                <span className="rounded-md bg-sky-500/15 px-2.5 py-1 font-medium text-sky-600">
                  Grid 1→2→3 cols
                </span>
                <span className="rounded-md bg-violet-500/15 px-2.5 py-1 font-medium text-violet-600">
                  Shadow &amp; Rounded
                </span>
                <span className="rounded-md bg-teal-500/15 px-2.5 py-1 font-medium text-teal-600">
                  Focus Ring
                </span>
              </div>
            </div>
          </article>
        </section>

        {/* Form & List Section */}
        <section
          className={`rounded-2xl border p-6 shadow-sm ${
            isDark ? 'border-slate-800 bg-slate-900' : 'border-slate-200 bg-white'
          }`}
        >
          <h2 className="text-lg font-semibold">Form &amp; List Style Check</h2>
          <p className={`mt-1 text-sm ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>
            Test input focus states, flex wrapping, and list borders.
          </p>

          <form onSubmit={handleAddNote} className="mt-4 flex flex-col gap-3 sm:flex-row">
            <input
              type="text"
              value={noteInput}
              onChange={(event) => setNoteInput(event.target.value)}
              placeholder="Type a quick test note..."
              className={`flex-1 rounded-xl border px-4 py-2.5 text-sm outline-none transition focus:ring-2 ${accent.ring} ${
                isDark
                  ? 'border-slate-700 bg-slate-950 text-slate-100 placeholder:text-slate-500'
                  : 'border-slate-300 bg-white text-slate-900 placeholder:text-slate-400'
              }`}
            />
            <button
              type="submit"
              className={`rounded-xl px-5 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 ${accent.button}`}
            >
              Add Note
            </button>
          </form>

          {notes.length === 0 ? (
            <p
              className={`mt-5 rounded-xl border border-dashed px-4 py-6 text-center text-sm ${
                isDark ? 'border-slate-800 text-slate-500' : 'border-slate-300 text-slate-500'
              }`}
            >
              No notes yet. Add one above to test list styling.
            </p>
          ) : (
            <ul
              className={`mt-5 divide-y rounded-xl border ${
                isDark ? 'divide-slate-800 border-slate-800' : 'divide-slate-200 border-slate-200'
              }`}
            >
              {notes.map((note) => (
                <li key={note.id} className="flex items-center justify-between gap-3 px-4 py-3 text-sm">
                  <span className="break-words">{note.text}</span>
                  <button
                    type="button"
                    onClick={() => setNotes((prev) => prev.filter((item) => item.id !== note.id))}
                    className={`shrink-0 rounded-md px-2 py-1 text-xs font-medium transition hover:cursor-pointer ${
                      isDark
                        ? 'text-slate-400 hover:bg-slate-800 hover:text-rose-400'
                        : 'text-slate-500 hover:bg-slate-100 hover:text-rose-600'
                    }`}
                  >
                    Remove
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>
      </main>
    </div>
  );
}

export default App;
