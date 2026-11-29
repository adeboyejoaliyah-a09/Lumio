import React, { useCallback, useEffect, useState } from 'react';
import { api, AssessmentFeedback, LearningPath, LearningQuestion, StudentProfile } from '../../services/api';
import { ScreenId } from '../../types';

interface DashboardScreenProps {
  user: StudentProfile;
  onNavigate: (screen: ScreenId) => void;
  onLogout: () => void;
}

function getOptions(options: unknown): string[] {
  if (Array.isArray(options)) return options.map(String);
  if (options && typeof options === 'object') {
    return Object.entries(options).map(([label, value]) => `${label}. ${String(value)}`);
  }
  return [];
}

export const DashboardScreen: React.FC<DashboardScreenProps> = ({
  user,
  onNavigate,
  onLogout,
}) => {
  const [profile, setProfile] = useState(user);
  const [paths, setPaths] = useState<LearningPath[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [savingProfile, setSavingProfile] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [question, setQuestion] = useState<LearningQuestion | null>(null);
  const [answer, setAnswer] = useState('');
  const [feedback, setFeedback] = useState<AssessmentFeedback | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [questionStartedAt, setQuestionStartedAt] = useState(0);

  const loadDashboard = useCallback(async () => {
    setError('');
    try {
      const [currentProfile, learningPaths] = await Promise.all([
        api.getProfile(),
        api.getLearningPaths(),
      ]);
      setProfile(currentProfile);
      setPaths(learningPaths);
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : 'Could not load your dashboard.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  const saveProfile = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSavingProfile(true);
    setError('');
    try {
      const updatedProfile = await api.updateProfile({
        full_name: profile.full_name,
        education_level: profile.education_level,
      });
      setProfile(updatedProfile);
    } catch (saveError) {
      setError(saveError instanceof Error ? saveError.message : 'Could not update your profile.');
    } finally {
      setSavingProfile(false);
    }
  };

  const startPath = async (pathId: string) => {
    setError('');
    setFeedback(null);
    setQuestion(null);
    setAnswer('');
    try {
      const session = await api.createLearningSession(pathId);
      const nextQuestion = await api.getNextQuestion(session.id);
      setSessionId(session.id);
      setQuestion(nextQuestion);
      setQuestionStartedAt(Date.now());
    } catch (startError) {
      setError(startError instanceof Error ? startError.message : 'Could not start this learning path.');
    }
  };

  const loadNextQuestion = async () => {
    if (!sessionId) return;
    setError('');
    setFeedback(null);
    setAnswer('');
    try {
      const nextQuestion = await api.getNextQuestion(sessionId);
      setQuestion(nextQuestion);
      setQuestionStartedAt(Date.now());
    } catch (nextError) {
      setError(nextError instanceof Error ? nextError.message : 'Could not load the next question.');
    }
  };

  const submitAnswer = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!sessionId || !question || !answer.trim()) return;
    setSubmitting(true);
    setError('');
    try {
      const result = await api.submitAnswer(sessionId, {
        question_id: question.id,
        response: answer.trim(),
        response_time_ms: Math.max(0, Date.now() - questionStartedAt),
      });
      setFeedback(result);
      await loadDashboard();
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : 'Could not submit your answer.');
    } finally {
      setSubmitting(false);
    }
  };

  const leaveAssessment = () => {
    setSessionId(null);
    setQuestion(null);
    setFeedback(null);
    setAnswer('');
    void loadDashboard();
  };

  return (
    <div className="min-h-screen bg-[#fbf8ff] px-4 py-10 md:px-12">
      <div className="mx-auto max-w-6xl">
        <div className="mb-8 flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-xs font-bold uppercase tracking-widest text-[#aa3600]">Lumio learning space</p>
            <h1 className="mt-2 text-3xl font-extrabold tracking-tight text-[#1a1b22]">
              Welcome, {profile.full_name}
            </h1>
            <p className="mt-2 text-sm text-[#444748]">Your profile, pathways, and learning progress.</p>
          </div>
          <button
            type="button"
            onClick={onLogout}
            className="rounded-full border border-[#e3e1ec] bg-white px-5 py-2.5 text-sm font-semibold text-[#1a1b22] hover:bg-[#f4f2fd]"
          >
            Log out
          </button>
        </div>

        {error && (
          <div role="alert" className="mb-6 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
            {error}
          </div>
        )}

        {sessionId && question ? (
          <section className="rounded-3xl border border-[#eeedf7] bg-white p-6 shadow-sm md:p-10">
            <button type="button" onClick={leaveAssessment} className="mb-6 text-sm font-semibold text-[#aa3600]">
              ← Back to learning paths
            </button>
            <p className="text-xs font-bold uppercase tracking-widest text-[#aa3600]">{question.concept_title}</p>
            <h2 className="mt-3 text-2xl font-bold text-[#1a1b22]">{question.prompt}</h2>
            {feedback ? (
              <div className="mt-8">
                <p className={`text-lg font-bold ${feedback.is_correct ? 'text-emerald-700' : 'text-[#aa3600]'}`}>
                  {feedback.is_correct ? 'Correct!' : 'Not quite yet.'}
                </p>
                {feedback.explanation && <p className="mt-2 text-sm text-[#444748]">{feedback.explanation}</p>}
                <button
                  type="button"
                  onClick={feedback.session_complete ? leaveAssessment : loadNextQuestion}
                  className="mt-6 rounded-full bg-black px-6 py-3 text-sm font-bold text-white"
                >
                  {feedback.session_complete ? 'Finish practice' : 'Next question'}
                </button>
              </div>
            ) : (
              <form onSubmit={submitAnswer} className="mt-8 space-y-5">
                {getOptions(question.options).length ? (
                  <div className="grid gap-3">
                    {getOptions(question.options).map((option) => (
                      <label key={option} className="flex cursor-pointer items-center gap-3 rounded-xl border border-[#e3e1ec] p-4 hover:bg-[#fbf8ff]">
                        <input
                          type="radio"
                          name="answer"
                          value={option}
                          checked={answer === option}
                          onChange={(event) => setAnswer(event.target.value)}
                          required
                        />
                        <span className="text-sm text-[#1a1b22]">{option}</span>
                      </label>
                    ))}
                  </div>
                ) : (
                  <label className="block">
                    <span className="mb-2 block text-sm font-semibold text-[#1a1b22]">Your answer</span>
                    <input
                      value={answer}
                      onChange={(event) => setAnswer(event.target.value)}
                      required
                      className="w-full rounded-xl border border-[#e3e1ec] bg-white px-4 py-3 text-sm outline-none focus:ring-2 focus:ring-black"
                    />
                  </label>
                )}
                <button
                  type="submit"
                  disabled={submitting}
                  className="rounded-full bg-black px-6 py-3 text-sm font-bold text-white disabled:opacity-50"
                >
                  {submitting ? 'Checking answer…' : 'Submit answer'}
                </button>
              </form>
            )}
          </section>
        ) : loading ? (
          <p className="py-12 text-center text-sm text-[#444748]">Loading your learning space…</p>
        ) : (
          <div className="grid gap-8 lg:grid-cols-[minmax(0,2fr)_minmax(280px,1fr)]">
            <section>
              <div className="mb-4 flex items-end justify-between gap-4">
                <div>
                  <p className="text-xs font-bold uppercase tracking-widest text-[#aa3600]">Your curriculum</p>
                  <h2 className="mt-1 text-2xl font-extrabold text-[#1a1b22]">Learning paths</h2>
                </div>
              </div>
              {paths.length ? (
                <div className="grid gap-4 sm:grid-cols-2">
                  {paths.map((path) => (
                    <article key={path.id} className="rounded-2xl border border-[#eeedf7] bg-white p-5 shadow-sm">
                      <p className="text-xs font-bold uppercase tracking-wide text-[#aa3600]">{path.level}</p>
                      <h3 className="mt-2 text-lg font-bold text-[#1a1b22]">{path.title}</h3>
                      <p className="mt-2 min-h-10 text-sm text-[#444748]">{path.description || 'Continue with this learning path.'}</p>
                      <p className="mt-4 text-xs text-[#747878]">
                        {path.concept_count} concepts · {path.answered_count}/{path.question_count} questions answered · {path.correct_count} correct
                      </p>
                      <button
                        type="button"
                        disabled={!path.question_count}
                        onClick={() => void startPath(path.id)}
                        className="mt-5 rounded-full bg-black px-5 py-2.5 text-sm font-bold text-white disabled:cursor-not-allowed disabled:opacity-40"
                      >
                        {path.question_count ? 'Start practice' : 'No assessment available'}
                      </button>
                    </article>
                  ))}
                </div>
              ) : (
                <div className="rounded-2xl border border-dashed border-[#c4c7c7] bg-white p-8 text-center">
                  <h3 className="font-bold text-[#1a1b22]">No learning paths available yet</h3>
                  <p className="mt-2 text-sm text-[#444748]">Learning paths will appear here when course content is added.</p>
                </div>
              )}
            </section>

            <aside className="h-fit rounded-2xl border border-[#eeedf7] bg-white p-6 shadow-sm">
              <p className="text-xs font-bold uppercase tracking-widest text-[#aa3600]">Student profile</p>
              <form onSubmit={saveProfile} className="mt-5 space-y-4">
                <label className="block">
                  <span className="mb-1.5 block text-xs font-bold text-[#1a1b22]">Full name</span>
                  <input
                    value={profile.full_name}
                    onChange={(event) => setProfile({ ...profile, full_name: event.target.value })}
                    required
                    className="w-full rounded-xl border border-[#e3e1ec] px-3 py-2.5 text-sm outline-none focus:ring-2 focus:ring-black"
                  />
                </label>
                <label className="block">
                  <span className="mb-1.5 block text-xs font-bold text-[#1a1b22]">Education level</span>
                  <input
                    value={profile.education_level}
                    onChange={(event) => setProfile({ ...profile, education_level: event.target.value })}
                    required
                    className="w-full rounded-xl border border-[#e3e1ec] px-3 py-2.5 text-sm outline-none focus:ring-2 focus:ring-black"
                  />
                </label>
                <p className="break-all text-xs text-[#747878]">{profile.email}</p>
                <button
                  type="submit"
                  disabled={savingProfile}
                  className="w-full rounded-full border border-black px-4 py-2.5 text-sm font-bold text-[#1a1b22] disabled:opacity-50"
                >
                  {savingProfile ? 'Saving…' : 'Save profile'}
                </button>
              </form>
              <button type="button" onClick={() => onNavigate('settings')} className="mt-4 text-xs font-semibold text-[#aa3600]">
                Account settings
              </button>
            </aside>
          </div>
        )}
      </div>
    </div>
  );
};
