"use strict";

// ---------------------------------------------------------------- UI text
const TEXT = {
  en: {
    appName: "Study Assistant", tagline: "Mathematics · works offline", unit: "Unit", grade: "Grade",
    tabLessons: "Lessons", tabSummary: "Summary", tabAsk: "Ask", tabQuiz: "Quiz", tabTeacher: "Teacher",
    heroTitle: "What will you learn today?",
    heroSub: "Read your textbook, see the big ideas, ask questions and test yourself.",
    continueLabel: "Continue where you stopped", yourUnits: "Your units", allUnits: "All units",
    lessonsCount: (n) => `${n} ${n === 1 ? "lesson" : "lessons"}`,
    lessonsRead: (a, b) => `${a} of ${b} lessons read`, bestQuiz: (p) => `Quiz ${p}%`,
    startHere: "Start here", nextUp: "Next up", lessonOf: (i, n) => `Lesson ${i} of ${n}`,
    minRead: (n) => `${n} min read`, allLessons: "All lessons", prev: "Previous", next: "Next lesson",
    textSize: "Text size", askAbout: "Ask about this lesson",
    openBook: "Open the textbook", bookPage: (p) => `Textbook, page ${p}`, newTab: "Open in a new tab", close: "Close",
    unitDoneTitle: "You reached the end of this unit!", unitDoneText: "Check what you remember with a short quiz, or look at the big ideas again.",
    takeQuiz: "Take the quiz", seeSummary: "See the summary",
    showSolution: "Show solution", hideSolution: "Hide solution", solution: "Solution", tryIt: "Try it yourself",
    goalsTitle: "By the end of this lesson you can", noteTitle: "Note", example: "Worked example",
    figureNote: (p) => `See the picture in your textbook${p ? `, page ${p}` : ""}`,
    summaryIntroTitle: "See the whole unit at a glance",
    summaryIntroText: "A concept map, the key rules, flashcards for the key terms and a worked example.",
    showSummary: "Show visual summary", summaryLoading: "Making the summary…",
    summaryWait: "The first time can take a few minutes. After that it opens at once.",
    regenerate: "Make a new summary", bigIdeas: "Big ideas", conceptMap: "Concept map",
    formulas: "Key formulas and rules", terms: "Key terms", tapToFlip: "Tap a card to see what it means",
    nextStep: "Show next step", answer: "Answer",
    askTitle: "Ask your textbook", askHint: "Ask anything about this unit. Answers come only from your textbook.",
    askPlaceholder: "e.g. What is a proper subset?", tryAsking: "Try asking", explain: (s) => `Explain ${s}`,
    thinking: "Looking in your textbook…", sources: "From your textbook:", page: "p.",
    quizIntroTitle: "Ready to test yourself?",
    quizIntroText: "A short quiz on this unit. Every answer is checked before you see it.",
    startQuiz: "Start quiz", quizInEnglish: "Quizzes are in English for now.",
    quizSteps: ["Reading the unit…", "Writing your questions…", "Checking every answer…", "Removing questions that are not clear…"],
    quizWait: "This usually takes 2–3 minutes.",
    questionOf: (i, n) => `Question ${i} of ${n}`, back: "Back", nextQuestion: "Next", submit: "Check my answers",
    score: (s, t) => `You scored ${s} out of ${t}`,
    resultGreat: "Excellent work!", resultGood: "Good effort. Look at the ones you missed.",
    resultTry: "Keep practising. Read the lessons again and try once more.",
    reviewTitle: "Review your answers", yourAnswer: "Your answer", correctAnswer: "Correct answer",
    newQuiz: "Try another quiz", reviewLessons: "Back to the lessons", noQuestions: "No questions could be made for this unit. Please try again.",
    teacherTitle: "Teacher view", teacherHint: "Choose which units students can see, and find where they struggle.",
    pin: "Teacher PIN", visible: "Visible", questions: "Questions", notFound: "Not in textbook", attempts: "Quiz attempts",
    average: "Average score", topQuestions: "Most asked", noData: "No questions yet",
    statQuestions: "Questions asked", ready: "Ready · offline",
    error: "Something went wrong:", modelDown: "The AI model is not running. Ask the lab admin to start it.",
    noUnits: "No units are available yet.",
    check: "Check", checking: "Checking your answer…", correct: "Correct", notQuite: "Not quite",
    tryAgain: "Try again", showAnswer: "Show answer", answerIs: "Answer", typeAnswer: "Type your answer",
    compare: "Compare with your answer", suggested: "Suggested answer",
    agree: "You and the assistant agree", differs: "The assistant got a different answer",
    showAssistant: "Show the assistant's answer", assistantAnswer: "Assistant's answer",
    trueL: "True", falseL: "False", needsPicture: "This question needs the picture in your textbook.",
    checkedByAI: "The AI assistant can be wrong. Ask your teacher to be sure.", checkedByCalc: "Checked with the calculator.",
    checkedByTeacher: "Answer from your teacher.", newChat: "New chat",
    keyMode: "Answer-key mode", keyModeHint: "Turn this on, open any lesson, and mark the right answer under each exercise question. Students then get an instant, reliable check instead of the AI's guess.",
    keyModeOn: "Answer-key mode is on", turnOff: "Turn off", keyLabel: "Answer key", save: "Save", clear: "Clear",
    summaryCol: "Summary", summaryWriting: "Writing… about 2 minutes", summaryDone: "New summary saved",
    gameMode: "Game mode", readMode: "Reading mode",
    journeyTitle: "Your maths journey", journeyHint: "Each stop is a unit. Tap one to start.",
    lessonsDone: (n) => `${n} ${n === 1 ? "lesson" : "lessons"} done`, start: "Start", keepGoing: "Continue",
    cardOf: (i, n) => `${i} / ${n}`, gotIt: "Got it", tried: "I tried it", askCard: "Ask about this",
    kindRead: "Read", kindTry: "Your turn", questionN: (n) => `Question ${n}`,
    lessonDone: "Lesson complete!", lessonDoneText: (n) => `You went through ${n} cards. Well done!`,
    readAgain: "Go through it again",
    chooseClass: "Which class are you in?", chooseClassHint: "Your teacher sees what your class works on.",
    noClass: "Continue without a class", changeClass: "Change class",
    findName: "Find your name", enterPin: "Type your PIN", signIn: "Sign in", signOut: "Sign out",
    skipSignIn: "Use without signing in", pinHint: "The 4 numbers on your card.", notYou: "Not you?",
    signInAgain: "Please sign in again.", classGone: "Your class is not in this year's list. Choose it again.",
    yourWork: "Work from your teacher", workRead: "Read", workQuiz: "Quiz", due: (d) => `Due ${d}`, done: "Done",
    staff: "Staff",
  },
  am: {
    appName: "የጥናት ረዳት", tagline: "ሂሳብ · ያለ ኢንተርኔት ይሰራል", unit: "ምዕራፍ", grade: "ክፍል",
    tabLessons: "ትምህርቶች", tabSummary: "ማጠቃለያ", tabAsk: "ጠይቅ", tabQuiz: "ፈተና", tabTeacher: "መምህር",
    heroTitle: "ዛሬ ምን መማር ይፈልጋሉ?",
    heroSub: "መጽሐፍዎን ያንብቡ፣ ዋና ሀሳቦችን ይመልከቱ፣ ጥያቄ ይጠይቁ እና ራስዎን ይፈትኑ።",
    continueLabel: "ካቆሙበት ይቀጥሉ", yourUnits: "ምዕራፎችዎ", allUnits: "ሁሉም ምዕራፎች",
    lessonsCount: (n) => `${n} ትምህርቶች`,
    lessonsRead: (a, b) => `ከ${b} ትምህርቶች ${a} ተነበዋል`, bestQuiz: (p) => `ፈተና ${p}%`,
    startHere: "ከዚህ ይጀምሩ", nextUp: "ቀጣይ", lessonOf: (i, n) => `ትምህርት ${i} ከ${n}`,
    minRead: (n) => `${n} ደቂቃ ንባብ`, allLessons: "ሁሉም ትምህርቶች", prev: "ያለፈው", next: "ቀጣይ ትምህርት",
    textSize: "የጽሑፍ መጠን", askAbout: "ስለዚህ ትምህርት ይጠይቁ",
    openBook: "መጽሐፉን ክፈት", bookPage: (p) => `መማሪያ መጽሐፍ፣ ገጽ ${p}`, newTab: "በአዲስ ትር ክፈት", close: "ዝጋ",
    unitDoneTitle: "የዚህን ምዕራፍ መጨረሻ ደርሰዋል!", unitDoneText: "የሚያስታውሱትን በአጭር ፈተና ያረጋግጡ፣ ወይም ዋና ሀሳቦችን እንደገና ይመልከቱ።",
    takeQuiz: "ፈተናውን ይውሰዱ", seeSummary: "ማጠቃለያውን ይመልከቱ",
    showSolution: "መፍትሔውን አሳይ", hideSolution: "መፍትሔውን ደብቅ", solution: "መፍትሔ", tryIt: "ራስዎ ይሞክሩ",
    goalsTitle: "በዚህ ትምህርት መጨረሻ የሚችሉት", noteTitle: "ማስታወሻ", example: "የተሰራ ምሳሌ",
    figureNote: (p) => `ምስሉን በመማሪያ መጽሐፍዎ ይመልከቱ${p ? `፣ ገጽ ${p}` : ""}`,
    summaryIntroTitle: "ምዕራፉን በአንድ እይታ ይመልከቱ",
    summaryIntroText: "የፅንሰ-ሀሳብ ካርታ፣ ቁልፍ ሕጎች፣ የቁልፍ ቃላት ካርዶች እና የተሰራ ምሳሌ።",
    showSummary: "የምስል ማጠቃለያ አሳይ", summaryLoading: "ማጠቃለያ እየተዘጋጀ ነው…",
    summaryWait: "የመጀመሪያው ጊዜ ጥቂት ደቂቃዎች ሊወስድ ይችላል። ከዚያ በኋላ ወዲያውኑ ይከፈታል።",
    regenerate: "አዲስ ማጠቃለያ አዘጋጅ", bigIdeas: "ዋና ሀሳቦች", conceptMap: "የፅንሰ-ሀሳብ ካርታ",
    formulas: "ቁልፍ ቀመሮች እና ሕጎች", terms: "ቁልፍ ቃላት", tapToFlip: "ትርጉሙን ለማየት ካርዱን ይንኩ",
    nextStep: "ቀጣዩን ደረጃ አሳይ", answer: "መልስ",
    askTitle: "መጽሐፍዎን ይጠይቁ", askHint: "ስለዚህ ምዕራፍ ማንኛውንም ይጠይቁ። መልሶቹ ከመማሪያ መጽሐፍዎ ብቻ ይመጣሉ።",
    askPlaceholder: "ለምሳሌ፡ ንዑስ ስብስብ ምንድን ነው?", tryAsking: "ይህን ይሞክሩ", explain: (s) => `Explain ${s}`,
    thinking: "በመጽሐፍዎ ውስጥ እየተፈለገ ነው…", sources: "ከመማሪያ መጽሐፍዎ፡", page: "ገጽ",
    quizIntroTitle: "ራስዎን ለመፈተን ዝግጁ ነዎት?",
    quizIntroText: "ስለዚህ ምዕራፍ አጭር ፈተና። እያንዳንዱ መልስ ከመታየቱ በፊት ይረጋገጣል።",
    startQuiz: "ፈተና ጀምር", quizInEnglish: "ፈተናዎች ለጊዜው በእንግሊዝኛ ብቻ ናቸው።",
    quizSteps: ["ምዕራፉ እየተነበበ ነው…", "ጥያቄዎችዎ እየተጻፉ ነው…", "እያንዳንዱ መልስ እየተረጋገጠ ነው…", "ግልጽ ያልሆኑ ጥያቄዎች እየተወገዱ ነው…"],
    quizWait: "ብዙውን ጊዜ 2–3 ደቂቃ ይወስዳል።",
    questionOf: (i, n) => `ጥያቄ ${i} ከ${n}`, back: "ተመለስ", nextQuestion: "ቀጣይ", submit: "መልሶቼን አረጋግጥ",
    score: (s, t) => `ከ${t} ውስጥ ${s} አግኝተዋል`,
    resultGreat: "እጅግ በጣም ጥሩ!", resultGood: "ጥሩ ሙከራ። የተሳሳቱትን ይመልከቱ።",
    resultTry: "ልምምድዎን ይቀጥሉ። ትምህርቶቹን እንደገና አንብበው ይሞክሩ።",
    reviewTitle: "መልሶችዎን ይከልሱ", yourAnswer: "የእርስዎ መልስ", correctAnswer: "ትክክለኛ መልስ",
    newQuiz: "ሌላ ፈተና ይሞክሩ", reviewLessons: "ወደ ትምህርቶቹ ተመለስ", noQuestions: "ለዚህ ምዕራፍ ጥያቄ ማዘጋጀት አልተቻለም። እባክዎ እንደገና ይሞክሩ።",
    teacherTitle: "የመምህር ገጽ", teacherHint: "ተማሪዎች የሚያዩዋቸውን ምዕራፎች ይምረጡ፣ የሚቸገሩበትንም ይመልከቱ።",
    pin: "የመምህር ፒን", visible: "ይታያል", questions: "ጥያቄዎች", notFound: "በመጽሐፉ የለም", attempts: "የፈተና ሙከራዎች",
    average: "አማካይ ውጤት", topQuestions: "በብዛት የተጠየቁ", noData: "እስካሁን ጥያቄ የለም",
    statQuestions: "የተጠየቁ ጥያቄዎች", ready: "ዝግጁ · ያለ ኢንተርኔት",
    error: "ችግር ተፈጥሯል፡", modelDown: "የኤአይ ሞዴሉ አልተጀመረም። የላብ አስተዳዳሪውን ይጠይቁ።",
    noUnits: "እስካሁን ምንም ምዕራፍ የለም።",
    check: "አረጋግጥ", checking: "መልስዎ እየተረጋገጠ ነው…", correct: "ትክክል", notQuite: "ገና አልሆነም",
    tryAgain: "እንደገና ሞክር", showAnswer: "መልሱን አሳይ", answerIs: "መልስ", typeAnswer: "መልስዎን ይጻፉ",
    compare: "ከመልስዎ ጋር ያወዳድሩ", suggested: "የተጠቆመ መልስ",
    agree: "እርስዎ እና ረዳቱ ተስማምታችኋል", differs: "ረዳቱ የተለየ መልስ አግኝቷል",
    showAssistant: "የረዳቱን መልስ አሳይ", assistantAnswer: "የረዳቱ መልስ",
    trueL: "እውነት", falseL: "ሐሰት", needsPicture: "ይህ ጥያቄ በመማሪያ መጽሐፍዎ ያለውን ምስል ይፈልጋል።",
    checkedByAI: "የኤአይ ረዳቱ ሊሳሳት ይችላል። እርግጠኛ ለመሆን መምህርዎን ይጠይቁ።", checkedByCalc: "በካልኩሌተር ተረጋግጧል።",
    checkedByTeacher: "መልሱ ከመምህርዎ ነው።", newChat: "አዲስ ውይይት",
    keyMode: "የመልስ ቁልፍ ሁነታ", keyModeHint: "ይህን ያብሩ፣ ማንኛውንም ትምህርት ይክፈቱ፣ እና በእያንዳንዱ የልምምድ ጥያቄ ስር ትክክለኛውን መልስ ምልክት ያድርጉ። ተማሪዎች ከኤአይ ግምት ይልቅ ፈጣን እና አስተማማኝ ማረጋገጫ ያገኛሉ።",
    keyModeOn: "የመልስ ቁልፍ ሁነታ በርቷል", turnOff: "አጥፋ", keyLabel: "የመልስ ቁልፍ", save: "አስቀምጥ", clear: "አጽዳ",
    summaryCol: "ማጠቃለያ", summaryWriting: "እየተጻፈ ነው… 2 ደቂቃ ያህል", summaryDone: "አዲስ ማጠቃለያ ተቀምጧል",
    gameMode: "የጨዋታ ሁነታ", readMode: "የንባብ ሁነታ",
    journeyTitle: "የሂሳብ ጉዞዎ", journeyHint: "እያንዳንዱ ማቆሚያ አንድ ምዕራፍ ነው። ለመጀመር አንዱን ይንኩ።",
    lessonsDone: (n) => `${n} ትምህርቶች ተጠናቀዋል`, start: "ጀምር", keepGoing: "ቀጥል",
    cardOf: (i, n) => `${i} / ${n}`, gotIt: "ገባኝ", tried: "ሞክሬዋለሁ", askCard: "ስለዚህ ይጠይቁ",
    kindRead: "አንብብ", kindTry: "የእርስዎ ተራ", questionN: (n) => `ጥያቄ ${n}`,
    lessonDone: "ትምህርቱ ተጠናቀቀ!", lessonDoneText: (n) => `${n} ካርዶችን አጠናቀዋል። ጎበዝ!`,
    readAgain: "እንደገና ይሂዱበት",
    chooseClass: "የየትኛው ክፍል ተማሪ ነዎት?", chooseClassHint: "መምህርዎ ክፍልዎ ምን እንደሚሠራ ያያሉ።",
    noClass: "ያለ ክፍል ይቀጥሉ", changeClass: "ክፍል ይቀይሩ",
    findName: "ስምዎን ይፈልጉ", enterPin: "ፒን ቁጥርዎን ያስገቡ", signIn: "ይግቡ", signOut: "ይውጡ",
    skipSignIn: "ሳይገቡ ይጠቀሙ", pinHint: "በካርድዎ ላይ ያሉት 4 ቁጥሮች።", notYou: "እርስዎ አይደሉም?",
    signInAgain: "እባክዎ እንደገና ይግቡ።", classGone: "ክፍልዎ በዚህ ዓመት ዝርዝር ውስጥ የለም። እንደገና ይምረጡ።",
    yourWork: "ከመምህርዎ የተሰጠ ሥራ", workRead: "ንባብ", workQuiz: "ፈተና", due: (d) => `እስከ ${d}`, done: "ተሠርቷል",
    staff: "ሠራተኞች",
  },
};

// ------------------------------------------------------------------ helpers
function localStorageGet(key) { try { return localStorage.getItem(key); } catch { return null; } }
function localStorageSet(key, value) { try { localStorage.setItem(key, value); } catch { /* private mode */ } }
function sessionStorageGet(key) { try { return sessionStorage.getItem(key); } catch { return null; } }
function sessionStorageSet(key, value) { try { sessionStorage.setItem(key, value); } catch { /* private mode */ } }
function loadJSON(key, fallback) { try { return JSON.parse(localStorageGet(key)) || fallback; } catch { return fallback; } }

const state = {
  lang: localStorageGet("lang") || "en",
  theme: localStorageGet("theme") || (window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light"),
  scale: Number(localStorageGet("scale")) || 1,
  mode: localStorageGet("mode") === "play" ? "play" : "read",   // "play" = game-like cards
  cards: null, cardIndex: 0,
  chat: [],                            // this unit's conversation: [{ question, answer }]
  keyMode: sessionStorageGet("keyMode") === "1", keys: new Map(),   // teacher marking the right answers
  pin: localStorageGet("pin") || "",
  library: [], grade: null,
  view: "home", tab: "lessons", unitId: null,
  section: null,                       // the lesson being read
  summary: null, summaryBusy: false,
  quiz: null, quizAnswers: [], quizIndex: 0, quizResult: null, quizBusy: false,
  health: null,
  // Who is learning: the class chosen on this computer, and (in PIN mode) the signed-in student.
  classes: [], studentMode: "anonymous",
  classId: localStorageGet("classId") || "",
  studentToken: sessionStorageGet("studentToken") || "",
  student: loadJSON("student", null),        // { name, classLabel } for the top bar
  work: [],                                  // assignments for the class, newest due first
};
// Reading progress and best quiz scores are kept on this device; for a signed-in student
// the server keeps them too, so the teacher sees who did the work.
const progress = loadJSON("progress", { read: {}, best: {}, last: null });
const saveProgress = () => localStorageSet("progress", JSON.stringify(progress));

const t = (key) => TEXT[state.lang][key] ?? TEXT.en[key] ?? key;
const $ = (sel) => document.querySelector(sel);

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") node.className = v;
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else if (v !== undefined && v !== null && v !== false) node.setAttribute(k, v === true ? "" : v);
  }
  for (const child of children.flat(Infinity)) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}

/** replaceChildren that skips null/false (the DOM method would print "null"). */
function fill(node, ...children) {
  node.replaceChildren(...children.flat(Infinity).filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

const ICONS = {
  book: '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>',
  layers: '<path d="M12 2 2 7l10 5 10-5-10-5z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/>',
  chat: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
  quiz: '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><path d="M22 4 12 14.01l-3-3"/>',
  left: '<path d="M19 12H5"/><path d="m12 19-7-7 7-7"/>',
  right: '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
  send: '<path d="m22 2-7 20-4-9-9-4z"/><path d="M22 2 11 13"/>',
  moon: '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>',
  sun: '<circle cx="12" cy="12" r="5"/><path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"/>',
  user: '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
  clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  x: '<path d="M18 6 6 18M6 6l12 12"/>',
  file: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M8 13h8M8 17h5"/>',
  external: '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><path d="M15 3h6v6"/><path d="M10 14 21 3"/>',
  image: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m21 15-5-5L5 21"/>',
  bulb: '<path d="M9 18h6M10 22h4"/><path d="M12 2a7 7 0 0 0-4 12.7c.6.5 1 1.3 1 2.3h6c0-1 .4-1.8 1-2.3A7 7 0 0 0 12 2z"/>',
  pencil: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
  target: '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
  game: '<path d="M6 11h4M8 9v4M15 12h.01M18 10h.01"/><path d="M17.32 5H6.68a4 4 0 0 0-3.978 3.59c-.006.052-.01.101-.017.152C2.604 9.416 2 14.456 2 16a3 3 0 0 0 3 3c1 0 1.5-.5 2-1l1.414-1.414A2 2 0 0 1 9.828 16h4.344a2 2 0 0 1 1.414.586L17 18c.5.5 1 1 2 1a3 3 0 0 0 3-3c0-1.545-.604-6.584-.685-7.258-.007-.05-.011-.1-.017-.151A4 4 0 0 0 17.32 5z"/>',
  star: '<path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/>',
  refresh: '<path d="M23 4v6h-6"/><path d="M1 20v-6h6"/><path d="M3.5 9a9 9 0 0 1 14.9-3.4L23 10M1 14l4.6 4.4A9 9 0 0 0 20.5 15"/>',
};
function icon(name) {
  const span = el("span", { class: "ico", "aria-hidden": "true" });
  // Fixed strings from ICONS above, never user or model text.
  span.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${ICONS[name]}</svg>`;
  return span;
}

/** Text with **bold** and `code` turned into elements (everything else stays plain text). */
function inline(text) {
  const out = [];
  const re = /\*\*(.+?)\*\*|`([^`]+)`/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(text.slice(last, m.index));
    out.push(m[1] !== undefined ? el("strong", {}, m[1]) : el("code", {}, m[2]));
    last = re.lastIndex;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}

/** Fill a node with paragraphs made from plain model text. */
function rich(node, text) {
  node.replaceChildren(
    ...text.split(/\n\s*\n/).filter((p) => p.trim()).map((para) =>
      el("p", {}, para.split("\n").flatMap((line, i) => (i ? [el("br"), inline(line)] : [inline(line)])))),
  );
}

function sourceBadge(src) {
  if (!src || !src.section) return null;
  if (src.pages !== undefined) return el("span", { class: "source" }, `§ ${src.section}${src.pages ? " · " + src.pages : ""}`);
  return el("span", { class: "source" }, `§ ${src.section}${src.page ? ` · ${t("page")} ${src.page}` : ""}`);
}

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (state.pin) headers["X-Teacher-Pin"] = state.pin;
  if (state.studentToken) headers["X-Student-Token"] = state.studentToken;
  else if (state.classId) headers["X-Class-Id"] = state.classId;
  const res = await fetch(path, { ...options, headers });
  if (!res.ok) {
    let detail = res.statusText;
    try { const body = await res.json(); detail = body.error?.message || body.detail || detail; } catch { /* not JSON */ }
    const err = new Error(detail);
    err.status = res.status;
    if (res.status === 401 && headers["X-Student-Token"]) {
      // The student's session ended (new card printed, or 6 hours passed).
      setStudent(null, null);
      setTimeout(() => go("#class"), 0);
    }
    throw err;
  }
  return res;
}

function errorText(err) {
  return err.status === 503 ? t("modelDown") : `${t("error")} ${err.message}`;
}

/** A "please wait" box with a timer; `lines` rotate while waiting. */
function waitBox(lines, note) {
  const label = el("strong", {}, lines[0]);
  const timer = el("span", { class: "timer" }, "0:00");
  const started = Date.now();
  const tick = setInterval(() => {
    const s = Math.floor((Date.now() - started) / 1000);
    timer.textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
    label.textContent = lines[Math.min(lines.length - 1, Math.floor(s / 20))];
  }, 1000);
  const node = el("div", { class: "card intro wait" },
    el("div", { class: "loader" }, el("i"), el("i"), el("i")), label, timer, note ? el("p", {}, note) : null);
  return { node, stop: () => clearInterval(tick) };
}

// ----------------------------------------------------------- units and looks
const HUES = [248, 172, 24, 330, 205, 142, 280, 38, 355, 190];
const GLYPHS = [
  [/inequal/i, "≤"], [/\bset/i, "∪"], [/integer/i, "±"], [/equation/i, "x"], [/ratio|percent|proportion/i, "%"],
  [/area|perimeter/i, "△"], [/congru/i, "≅"], [/data|statistic/i, "∑"], [/square|root|cube/i, "√"], [/variable/i, "xy"],
];
const allUnits = () => state.library.flatMap((g) => g.units.map((u) => ({ ...u, grade: g.grade })));
const unitById = (id) => allUnits().find((u) => u.id === id);
const currentUnit = () => unitById(state.unitId);
const unitHue = (unit) => HUES[Math.max(0, allUnits().findIndex((u) => u.id === unit.id)) % HUES.length];
const unitGlyph = (unit) => (GLYPHS.find(([re]) => re.test(unit.title)) || [0, String(unit.number)])[1];
const readCount = (unit) => unit.sections.filter((s) => progress.read[s.id]).length;
const secLabel = (s) => (String(s.number).startsWith("S") ? s.title : `${s.number} ${s.title}`);
const unitHash = (id, tab = "lessons", sectionId) =>
  `#unit/${encodeURIComponent(id)}/${tab}${sectionId ? "/" + encodeURIComponent(sectionId) : ""}`;

function go(hash) {
  if (location.hash === hash) route(); else location.hash = hash;
}

// ------------------------------------------------------------- language/theme
function applyLanguage() {
  document.documentElement.lang = state.lang;
  document.querySelectorAll("[data-i18n]").forEach((n) => { n.textContent = t(n.dataset.i18n); });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((n) => { n.placeholder = t(n.dataset.i18nPlaceholder); });
  document.querySelectorAll(".lang button").forEach((b) => b.classList.toggle("active", b.dataset.lang === state.lang));
  document.title = t("appName");
  renderStatus();
}

function applyTheme() {
  document.documentElement.dataset.theme = state.theme;
  $("#themeBtn").replaceChildren(icon(state.theme === "dark" ? "sun" : "moon"));
}

function applyMode() {
  const play = state.mode === "play";
  document.documentElement.dataset.mode = state.mode;
  const btn = $("#modeBtn");
  btn.replaceChildren(icon(play ? "book" : "game"), el("span", {}, t(play ? "readMode" : "gameMode")));
  btn.setAttribute("aria-pressed", String(play));
  btn.title = t(play ? "readMode" : "gameMode");
}

$("#modeBtn").addEventListener("click", () => {
  state.mode = state.mode === "play" ? "read" : "play";
  localStorageSet("mode", state.mode);
  applyMode();
  renderHome();
  if (currentUnit()) renderLessons();
  window.scrollTo(0, 0);
});

document.querySelectorAll(".lang button").forEach((b) =>
  b.addEventListener("click", () => {
    if (state.lang === b.dataset.lang) return;
    state.lang = b.dataset.lang;
    localStorageSet("lang", state.lang);
    state.summary = null;               // summaries are written per language
    applyLanguage();
    applyMode();
    renderAll();
  }),
);

$("#themeBtn").addEventListener("click", () => {
  state.theme = state.theme === "dark" ? "light" : "dark";
  localStorageSet("theme", state.theme);
  applyTheme();
  if (state.summary) renderSummary();   // redraw the concept map in the new colours
});

document.querySelectorAll(".tabs button").forEach((b) =>
  b.addEventListener("click", () =>
    go(unitHash(state.unitId, b.dataset.tab, b.dataset.tab === "lessons" ? state.section?.id : null))),
);

// ------------------------------------------------------------------- routing
const TABS = ["lessons", "summary", "ask", "quiz"];

function showView(name) {
  state.view = name;
  document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === `view-${name}`));
}

function showTab(name) {
  state.tab = name;
  document.querySelectorAll(".tabs button").forEach((b) => b.classList.toggle("active", b.dataset.tab === name));
  document.querySelectorAll(".panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${name}`));
}

function route() {
  const parts = location.hash.replace(/^#\/?/, "").split("/").map(decodeURIComponent);
  updateReadProgress();
  if (parts[0] === "teacher") {
    showView("teacher");
    loadTeacher();
    return;
  }
  if (parts[0] === "class") {
    showView("class");
    renderClassPicker(parts[1] || null);
    return;
  }
  if (parts[0] === "unit" && unitById(parts[1])) {
    if (state.unitId !== parts[1]) setUnit(parts[1]);
    showView("unit");
    showTab(TABS.includes(parts[2]) ? parts[2] : "lessons");
    if (state.tab === "lessons") {
      const sectionId = parts[3] || null;
      if (sectionId && sectionId !== state.section?.id) loadSection(sectionId);
      else if (!sectionId && state.section) { state.section = null; renderLessons(); }
    }
    if (state.tab === "ask") $("#question").focus({ preventScroll: true });
    return;
  }
  showView("home");
  renderHome();
}
window.addEventListener("hashchange", route);

function setUnit(id) {
  state.unitId = id;
  state.section = null;
  state.summary = null; state.summaryBusy = false;
  state.quiz = null; state.quizResult = null; state.quizBusy = false;
  state.chat = [];
  if (state.keyMode) loadKeys(id);
  const unit = currentUnit();
  $("#view-unit").className = "view accent";
  $("#view-unit").style.setProperty("--h", unitHue(unit));
  renderUnitHero();
  renderLessons();
  renderSummary();
  renderAskEmpty(true);
  renderQuiz();
}

function renderAll() {
  renderHome();
  if (currentUnit()) {
    renderUnitHero();
    renderLessons();
    if (!state.summaryBusy) renderSummary();
    renderAskEmpty(false);
    if (!state.quizBusy) renderQuiz();
  }
  if (state.view === "teacher") loadTeacher();
  if (state.view === "class") route();
  renderWho();
}

// ------------------------------------------------------------- textbook PDF
/** Address of the real textbook page (printed page number), or null if the PDF is not on this PC. */
function pdfLink(unit, page) {
  if (!unit?.pdf) return null;
  return `${unit.pdf.url}#page=${Math.max(1, (page || 1) + unit.pdf.page_offset)}`;
}

/** Show the textbook over the page. Browsers without a built-in PDF viewer get a new tab instead. */
function openPdf(unit, page) {
  const url = pdfLink(unit, page);
  if (!url) return;
  if (navigator.pdfViewerEnabled === false) { window.open(url, "_blank", "noopener"); return; }
  const close = () => { overlay.remove(); document.removeEventListener("keydown", onKey); document.body.style.overflow = ""; opener?.focus(); };
  const onKey = (e) => { if (e.key === "Escape") close(); };
  const opener = document.activeElement;
  const closeBtn = el("button", { class: "icon-btn", type: "button", "aria-label": t("close"), onclick: close }, icon("x"));
  const overlay = el("div", { class: "pdf-overlay", role: "dialog", "aria-modal": "true", "aria-label": unit.book },
    el("div", { class: "pdf-box" },
      el("div", { class: "pdf-bar" },
        el("strong", {}, icon("file"), el("span", {}, page ? `${unit.book} · ${t("page")} ${page}` : unit.book)),
        el("a", { class: "btn", href: url, target: "_blank", rel: "noopener" }, icon("external"), el("span", {}, t("newTab"))),
        closeBtn),
      el("iframe", { src: url, title: unit.book })));
  overlay.addEventListener("click", (e) => { if (e.target === overlay) close(); });
  document.addEventListener("keydown", onKey);
  document.body.style.overflow = "hidden";
  document.body.append(overlay);
  closeBtn.focus();
}

// ---------------------------------------------------------------------- home
async function loadLibrary() {
  let data;
  try {
    data = await (await api("/api/library")).json();
  } catch (err) {
    if (err.status !== 404 || !state.classId) throw err;
    setClass("");  // the class is from last year, or was removed
    data = await (await api("/api/library")).json();
  }
  await loadWork();
  state.library = data.grades;
  if (!state.library.some((g) => g.grade === state.grade)) {
    // A student's own grade first; then where they stopped last time.
    const classGrade = Number(state.classes.find((c) => c.id === state.classId)?.grade);
    const own = state.library.some((g) => g.grade === classGrade) ? classGrade : null;
    state.grade = own ?? unitById(progress.last?.unitId)?.grade ?? state.library[0]?.grade ?? null;
  }
}

function renderHome() {
  const box = $("#home");
  if (!state.library.length) { box.replaceChildren(el("p", { class: "muted" }, t("noUnits"))); return; }
  const lastUnit = unitById(progress.last?.unitId);
  const lastSection = lastUnit?.sections.find((s) => s.id === progress.last.sectionId);
  const grade = state.library.find((g) => g.grade === state.grade) || state.library[0];

  fill(box,
    renderWork(),
    lastSection
      ? el("button", { class: "continue accent", style: `--h:${unitHue(lastUnit)}`, onclick: () => go(unitHash(lastUnit.id, "lessons", lastSection.id)) },
          el("span", { class: "glyph" }, unitGlyph(lastUnit)),
          el("span", { class: "grow" }, el("small", {}, t("continueLabel")), el("strong", {}, secLabel(lastSection)),
            el("span", { class: "muted" }, `${t("grade")} ${lastUnit.grade} · ${t("unit")} ${lastUnit.number}: ${lastUnit.title}`)),
          el("span", { class: "go" }, icon("right")))
      : null,
    el("div", { class: "section-head" },
      el("h2", {}, t("yourUnits")),
      state.library.length > 1
        ? el("div", { class: "pills" }, state.library.map((g) =>
            el("button", { class: g.grade === grade.grade ? "active" : "", onclick: () => { state.grade = g.grade; renderHome(); } },
              `${t("grade")} ${g.grade}`)))
        : null),
    state.mode === "play" ? renderJourney(grade) : el("div", { class: "unit-grid" }, grade.units.map((u) => {
      const unit = { ...u, grade: grade.grade };
      const read = readCount(unit), total = unit.sections.length, best = progress.best[unit.id];
      return el("button", { class: "unit-card accent", style: `--h:${unitHue(unit)}`, onclick: () => go(unitHash(unit.id)) },
        el("span", { class: "glyph" }, unitGlyph(unit)),
        el("span", { class: "eyebrow" }, `${t("unit")} ${unit.number}`),
        el("h3", {}, unit.title),
        el("div", { class: "bar" }, el("i", { style: `width:${total ? (read / total) * 100 : 0}%` })),
        el("div", { class: "meta" },
          el("span", {}, read ? t("lessonsRead")(read, total) : t("lessonsCount")(total)),
          best !== undefined ? el("span", { class: "chip good" }, t("bestQuiz")(best)) : null));
    })),
  );
}

/** Game mode home: the units of a grade as stops along a winding path. */
function renderJourney(grade) {
  const units = grade.units.map((u) => ({ ...u, grade: grade.grade }));
  const STEP = 168, TOP = 70, XS = [22, 50, 78, 50];            // x in % of the width
  const pos = units.map((_, i) => ({ x: XS[i % XS.length], y: TOP + i * STEP }));
  const height = TOP + (units.length - 1) * STEP + 130;
  const current = units.find((u) => readCount(u) < u.sections.length);
  const doneLessons = units.reduce((n, u) => n + readCount(u), 0);
  let d = "";
  pos.forEach((p, i) => {
    if (!i) { d = `M ${p.x} ${p.y}`; return; }
    const q = pos[i - 1], mid = (q.y + p.y) / 2;
    d += ` C ${q.x} ${mid}, ${p.x} ${mid}, ${p.x} ${p.y}`;
  });
  const road = el("div", { class: "road", "aria-hidden": "true" });
  // Fixed markup; the only variable parts are numbers computed above.
  road.innerHTML = `<svg viewBox="0 0 100 ${height}" preserveAspectRatio="none"><path d="${d}" vector-effect="non-scaling-stroke"/></svg>`;
  return el("div", { class: "journey" },
    el("div", { class: "journey-head" },
      el("p", { class: "muted" }, t("journeyHint")),
      el("span", { class: "chip star" }, icon("star"), t("lessonsDone")(doneLessons))),
    el("div", { class: "journey-map", style: `height:${height}px` },
      road,
      units.map((unit, i) => {
        const read = readCount(unit), total = unit.sections.length, best = progress.best[unit.id];
        const done = total > 0 && read === total, now = unit === current;
        return el("button", {
          class: `stop accent${done ? " done" : ""}${now ? " now" : ""}`, style: `--h:${unitHue(unit)};left:${pos[i].x}%;top:${pos[i].y}px`,
          onclick: () => go(unitHash(unit.id)),
        },
          now ? el("span", { class: "tag" }, read ? t("keepGoing") : t("start")) : null,
          el("span", { class: "ball" }, done ? icon("check") : unitGlyph(unit)),
          el("strong", {}, `${unit.number} · ${unit.title}`),
          el("small", {}, `${read}/${total}`, best !== undefined ? ` · ★ ${best}%` : ""));
      })));
}

// ----------------------------------------------------------------- unit view
function renderUnitHero() {
  const unit = currentUnit();
  if (!unit) return;
  const read = readCount(unit), total = unit.sections.length;
  $("#unitHero").replaceChildren(
    el("a", { class: "back-link", href: "#" }, icon("left"), t("allUnits")),
    el("div", { class: "unit-title" },
      el("span", { class: "glyph" }, unitGlyph(unit)),
      el("div", {},
        el("span", { class: "eyebrow" }, `${t("grade")} ${unit.grade} · ${t("unit")} ${unit.number}`),
        el("h1", {}, unit.title))),
    el("div", { class: "unit-progress" },
      el("div", { class: "bar" }, el("i", { style: `width:${total ? (read / total) * 100 : 0}%` })),
      el("span", {}, t("lessonsRead")(read, total))),
  );
  if (unit.pdf) {
    $("#unitHero .unit-title").append(
      el("button", { class: "btn book-btn", type: "button", onclick: () => openPdf(unit, unit.sections[0]?.first_page) }, icon("file"), el("span", {}, t("openBook"))));
  }
}

function renderLessons() {
  if (!state.section) renderPath();
  else if (state.mode === "play") renderCards();
  else renderReader();
}

function renderPath() {
  const unit = currentUnit();
  const firstUnread = unit.sections.find((s) => !progress.read[s.id]);
  const anyRead = readCount(unit) > 0;
  $("#lessons").replaceChildren(
    el("div", { class: "path" }, unit.sections.map((s, i) => {
      const read = !!progress.read[s.id], isNext = s === firstUnread;
      return el("button", { class: `step${read ? " read" : ""}${isNext ? " next" : ""}`, onclick: () => go(unitHash(unit.id, "lessons", s.id)) },
        el("span", { class: "num" }, read ? icon("check") : i + 1),
        el("span", { class: "grow" }, el("strong", {}, secLabel(s)), el("small", {}, s.pages)),
        isNext ? el("span", { class: "chip accented" }, anyRead ? t("nextUp") : t("startHere")) : null,
        el("span", { class: "arrow" }, icon("right")));
    })),
  );
  updateReadProgress();
}

async function loadSection(sectionId) {
  const unitId = state.unitId;
  $("#lessons").replaceChildren(el("div", { class: "card intro" }, el("div", { class: "loader" }, el("i"), el("i"), el("i"))));
  try {
    const section = await (await api(`/api/sections/${encodeURIComponent(sectionId)}`)).json();
    if (state.unitId !== unitId) return;
    state.section = section;
    progress.last = { unitId, sectionId };
    saveProgress();
    renderLessons();
    window.scrollTo(0, 0);
  } catch (err) {
    $("#lessons").replaceChildren(el("p", { class: "error" }, errorText(err)));
  }
}

function markRead(sectionId) {
  if (progress.read[sectionId]) return;
  progress.read[sectionId] = 1;
  saveProgress();
  renderUnitHero();
  if (state.studentToken) {
    api(`/api/student/sections/${encodeURIComponent(sectionId)}/done`, { method: "POST" })
      .then(loadWork).then(() => { if (state.view === "home") renderHome(); }).catch(() => { /* kept on this device */ });
  }
}

// ----------------------------------------------- textbook text → lesson blocks
const RE = {
  junk: [/^Grade\s+\d+\s+Mathematics\s*$/i, /^\[[^a-z]*\]$/, /^[.\s·•…]+$/],
  md: /^#{1,4}\s+(.*)$/,
  secnum: /^\d+(?:\.\d+)+\.?$/,
  numHeading: /^(\d+(?:\.\d+)+)\.?\s+([A-Z][^.?!=]{2,70})$/,
  letterHeading: /^[A-Z]\.\s+[A-Z][^=.?!:,]{2,48}$/,
  exercise: /^(Exercise\s+\d[\d.]*[A-Z]?)\s*:?\s*(.*)$/i,
  review: /^(Review\s+Exercises?\b[^.?!]{0,40})$/i,
  roman: /^(?:I{1,3}|IV|VI{0,3}|IX|X)\s*[.)]?$/,
  optionLine: /^\(?([A-E])\s*[.)]\s*(.*)$/,
  activity: /^((?:Activity|Group\s*Work|Class\s*Activity)\s+\d[\d.]*)\s*:?\s*(.*)$/i,
  definition: /^((?:Definition|Theorem|Rule|Property)\s+\d[\d.]*)\s*:?\s*(.*)$/,
  example: /^(Examples?\s*\d*)\s*(?:[:.]\s*(.*)|$)|^(Example\s+\d+)\s+(.*)$/,
  solution: /^Solutions?\s*(?::\s*(.*)|$)/,
  note: /^(Note|Remember|Remark)\s*[:!]\s*(.*)$/,
  goals: /^By the end of (?:this|these) (?:section|unit|lesson)[^:]*:?\s*(.*)$/i,
  figure: /^(Figure\s+\d[\d.]*)\s*(.*)$/,
  item: /^(\(?[a-z]\)|[a-z]\.|\d{1,2}[.)]|[-•])\s+(.*)$/,
};
// ---- items printed in columns: "a) … c) … e) …" / "b) … d) … f) …"
// OCR sometimes drops the space after "e." ("e.C∪B"); "e.g." is not a marker.
const LETTER_MARK = { ")": /(^|\s)\(?([a-z])\)\s+/g, ".": /(^|\s)([a-z])\.(?![a-z]\.)\s*(?=\S)/g };
const LETTER_LINE = /^\(?([a-z])(?:\)\s|\.(?![a-z]\.)\s*(?=\S))/;
const LONE_NUMBER = /^\d{1,3}$/;

/**
 * One printed row holding several items → one line per item, or null. To leave
 * ordinary sentences alone ("… of x. Find …"), every marker must use the same
 * style as the first and the letters must step evenly: a c e, or a b c.
 */
function splitRow(line) {
  const first = line.match(LETTER_LINE);
  if (!first) return null;
  const style = first[0].trim().slice(-1);
  const marks = [...line.matchAll(LETTER_MARK[style])];
  if (marks.length < 2) return null;
  const letters = marks.map((m) => m[2].charCodeAt(0));
  const step = letters[1] - letters[0];
  if (step < 1 || step > 4 || letters.some((c, k) => k && c - letters[k - 1] !== step)) return null;
  return marks.map((m, k) => line.slice(m.index + m[1].length, k + 1 < marks.length ? marks[k + 1].index : undefined).trim()
    .replace(/^(\(?[a-z][.)])\s*/, "$1 "));                                // "e.C∪B" → "e. C∪B"
}

/**
 * The textbook prints short exercise items in a grid, and the text comes out
 * row by row (a, c, e, then b, d, f). Split each row into items and put the
 * run back in a, b, c order. A bare number between items is half of a printed
 * fraction that cannot be rebuilt, so that item points to the textbook instead.
 */
function splitColumns(lines) {
  const out = [];
  for (let i = 0; i < lines.length; i++) {
    // a row of several items, or one item per line printed column-wise ("a." "c." "b." "d.")
    const grid = splitRow(lines[i]);
    const first = grid || (LETTER_LINE.test(lines[i]) && LETTER_LINE.test(lines[i + 1] || "") ? [lines[i]] : null);
    if (!first) { out.push(lines[i]); continue; }
    const run = [...first];
    let j = i + 1;
    for (; j < lines.length; j++) {
      // inside a grid a bare number is half a fraction; elsewhere it may be the page number
      if (grid && LONE_NUMBER.test(lines[j])) { run[run.length - 1] += " (fraction, see textbook)"; continue; }
      const more = splitRow(lines[j]) || (LETTER_LINE.test(lines[j]) ? [lines[j]] : null);
      if (!more) break;
      run.push(...more);
    }
    const letters = run.map((s) => s.match(LETTER_LINE)[1]);
    if (new Set(letters).size === letters.length) run.sort((a, b) => a.match(LETTER_LINE)[1].localeCompare(b.match(LETTER_LINE)[1]));
    out.push(...run);
    i = j - 1;
  }
  return out;
}

/** OCR spacing: "30. 91" → "30.91", "(9.1) ²" → "(9.1)²". */
const tidyMaths = (text) => text.replace(/(\d)\.\s+(\d)/g, "$1.$2").replace(/([)\d])\s+([²³])/g, "$1$2");

const CLOSES_AFTER_SENTENCE = new Set(["definition", "note", "goals"]);
const KEEPS_ACROSS_PAGES = new Set(["example", "exercise", "activity", "solution"]);

/**
 * The textbook arrives as plain lines per page (some from OCR). Group them into
 * definitions, examples, exercises and so on, so the page is not a wall of text.
 * Anything not recognised stays an ordinary paragraph.
 */
function parseSection(pages) {
  const blocks = [];
  let cur = null, target = null, open = false;

  let pageNow = null;
  const begin = (type, title) => { cur = { type, title, parts: [], page: pageNow }; blocks.push(cur); target = cur.parts; open = false; };
  const inExercise = () => cur && (cur.type === "exercise" || cur.type === "activity") && target === cur.parts;
  const close = () => { cur = null; target = null; open = false; };
  const ensure = () => { if (!cur) begin("text"); };
  const after = (line) => {
    const ends = /[.?!]["”)]?$/.test(line);
    open = !(ends && line.length < 60);
    if (ends && cur && CLOSES_AFTER_SENTENCE.has(cur.type) && target === cur.parts) close();
  };
  const addText = (line) => {
    ensure();
    const last = target[target.length - 1];
    if (open && last?.kind === "p") last.text += " " + line;
    else if (open && last?.kind === "list") last.items[last.items.length - 1].text += " " + line;
    else target.push({ kind: "p", text: line });
    after(line);
  };
  // "= 16.2" pushed onto its own line (after the next question) by a superscript:
  // give it back to the last item that is still missing its "= …".
  const attachEquals = (line) => {
    for (let p = target.length - 1; p >= 0; p--) {
      const items = target[p].kind === "list" ? target[p].items : [];
      for (let k = items.length - 1; k >= 0; k--) {
        if (!items[k].text.includes("=") && /[²³)\]]$/.test(items[k].text)) { items[k].text += " " + tidyMaths(line); return true; }
      }
    }
    return false;
  };
  const addItem = (marker, text) => {
    text = tidyMaths(text);
    ensure();
    const last = target[target.length - 1];
    if (last?.kind === "list") last.items.push({ marker, text }); else target.push({ kind: "list", items: [{ marker, text }] });
    after(text);
  };
  const heading = (text) => { close(); blocks.push({ type: "heading", text }); };

  for (const pg of pages) {
    pageNow = pg.page ?? null;
    if (pg.page !== null && pg.page !== undefined) {
      if (cur && KEEPS_ACROSS_PAGES.has(cur.type)) { target.push({ kind: "page", page: pg.page }); open = false; }
      else { close(); blocks.push({ type: "page", page: pg.page }); }
    }
    const lines = splitColumns(pg.text.split("\n").map((s) => s.trim()).filter(Boolean));
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];
      let m;
      if (RE.junk.some((re) => re.test(line)) || line === String(pg.page)) continue;
      if ((m = line.match(RE.md))) heading(m[1]);
      else if (RE.secnum.test(line) && lines[i + 1] && /^[A-Z]/.test(lines[i + 1]) && lines[i + 1].length < 70) {
        heading(`${line.replace(/\.$/, "")} ${lines[++i]}`);
      }
      else if ((m = line.match(RE.numHeading))) heading(`${m[1]} ${m[2]}`);
      else if ((m = line.match(RE.exercise))) { begin("exercise", m[1].replace(/\.$/, "")); if (m[2]) addText(m[2]); }
      else if ((m = line.match(RE.review))) begin("exercise", m[1]);
      else if (inExercise() && RE.roman.test(line)) open = false;                       // "I.", "II." part numbers
      else if (inExercise() && /^=\s*\S/.test(line) && attachEquals(line)) open = false;
      else if (inExercise() && (m = line.match(RE.optionLine))) { target.push({ kind: "opt", letter: m[1], text: m[2] }); open = false; }
      else if ((m = line.match(RE.activity))) { begin("activity", m[1].replace(/\.$/, "")); if (m[2]) addText(m[2]); }
      else if ((m = line.match(RE.definition))) { begin("definition", m[1].replace(/\.$/, "")); if (m[2]) addText(m[2]); }
      else if ((m = line.match(RE.example))) { begin("example", m[1] || m[3]); if (m[2] || m[4]) addText(m[2] || m[4]); }
      else if ((m = line.match(RE.solution))) {
        if (cur?.type === "example") { cur.solution = []; target = cur.solution; open = false; } else begin("solution");
        if (m[1]) addText(m[1]);
      }
      else if ((m = line.match(RE.note))) { begin("note", m[1]); if (m[2]) addText(m[2]); }
      else if ((m = line.match(RE.goals))) { begin("goals"); if (m[1]) addText(m[1]); }
      else if ((m = line.match(RE.figure))) { ensure(); target.push({ kind: "figure", label: m[1], caption: m[2], page: pg.page }); open = false; }
      else if (RE.letterHeading.test(line) && !(cur && KEEPS_ACROSS_PAGES.has(cur.type))) heading(line);
      else if ((m = line.match(RE.item))) addItem(/^[-•]$/.test(m[1]) ? "•" : m[1], m[2]);
      else addText(line);
    }
  }
  return blocks.filter((b) => b.type === "heading" || b.type === "page" || b.parts.length || b.solution?.length);
}

function pageMark(page) {
  const unit = currentUnit();
  return el("div", { class: "page-mark" },
    unit?.pdf
      ? el("button", { type: "button", title: t("bookPage")(page), onclick: () => openPdf(unit, page) }, icon("file"), `${t("page")} ${page}`)
      : `${t("page")} ${page}`);
}

function renderParts(parts) {
  return parts.map((part) => {
    if (part.kind === "p") return el("p", {}, inline(part.text));
    if (part.kind === "page") return pageMark(part.page);
    if (part.kind === "opt") return el("p", {}, `${part.letter}. ${part.text}`);
    if (part.kind === "figure") {
      const unit = currentUnit();
      const body = [icon("image"), el("span", {}, el("b", {}, part.label), part.caption ? ` ${part.caption}` : "", ` · ${t("figureNote")(part.page)}`)];
      return el("p", {}, unit?.pdf && part.page
        ? el("button", { class: "figure", type: "button", onclick: () => openPdf(unit, part.page) }, body)
        : el("span", { class: "figure" }, body));
    }
    return el("ol", { class: "items" }, part.items.map((it) =>
      el("li", { class: /^\(?[a-z]/.test(it.marker) ? "sub" : "" }, el("span", { class: "mk" }, it.marker), el("span", {}, inline(it.text)))));
  });
}

// ------------------------------------------------- exercises you can answer
/** "… true? A. x B. y C. z" → the question and its options. */
function splitOptions(text) {
  const found = [];
  let from = 0;
  for (const letter of "ABCDE") {
    const re = new RegExp(`(?:^|\\s)\\(?${letter}\\s*[.)]\\s*`, "g");
    re.lastIndex = from;
    const m = re.exec(text);
    if (!m) break;
    found.push([m.index, re.lastIndex]);
    from = re.lastIndex;
  }
  if (found.length < 3) return { stem: text, options: [] };
  return {
    stem: text.slice(0, found[0][0]).trim(),
    options: found.map(([, end], k) => text.slice(end, k + 1 < found.length ? found[k + 1][0] : undefined).trim()),
  };
}

const NEEDS_PICTURE = /\b(venn|diagram|figure|shown|shaded|graph|number line|table|draw|sketch|picture|below|above|see textbook)\b/i;
const IS_TRUE_FALSE = /\btrue\b[\s\S]*\bfalse\b/i;

/**
 * Turn an exercise block into instructions and questions. A question is
 * multiple choice (options found in the text), true/false (the instruction
 * says so) or open (the student types an answer).
 */
function exerciseEntries(block) {
  const tokens = [];
  let page = block.page;
  for (const part of block.parts) {
    if (part.kind === "p") tokens.push({ t: "p", text: part.text });
    else if (part.kind === "list") part.items.forEach((it) => tokens.push({ t: "item", marker: it.marker, text: it.text }));
    else if (part.kind === "opt") tokens.push({ t: "opt", text: part.text });
    else if (part.kind === "page") tokens.push({ t: "page", page: part.page });
    else tokens.push({ t: "part", part });
  }
  const entries = [];
  let instruction = "", tf = false, stem = null, last = null;
  const question = (marker, text, context, isTF) => {
    const { stem: body, options } = splitOptions(text);
    last = { kind: "q", label: marker, text: body, options, tf: isTF, context, page };
    entries.push(last);
  };
  tokens.forEach((tok, i) => {
    if (tok.t === "page") page = tok.page;
    else if (tok.t === "part") entries.push({ kind: "part", part: tok.part });
    else if (tok.t === "opt") {
      if (last) last.options.push(tok.text); else entries.push({ kind: "text", text: tok.text });
    } else if (tok.t === "p") {
      const inline = splitOptions(tok.text);
      if (last && inline.options.length && !inline.stem) last.options.push(...inline.options);
      else if (last && !last.options.length && inline.options.length) { last.text += ` ${inline.stem}`; last.options.push(...inline.options); }
      else { instruction = tok.text; tf = IS_TRUE_FALSE.test(tok.text); stem = null; last = null; entries.push({ kind: "text", text: tok.text }); }
    } else if (/^\d/.test(tok.marker)) {
      const next = tokens[i + 1];
      if (next?.t === "item" && !/^\d/.test(next.marker)) {                 // "1. For each of these …" + a. b. c.
        stem = { text: tok.text, tf: IS_TRUE_FALSE.test(tok.text) };
        last = null;
        entries.push({ kind: "text", text: tok.text, label: tok.marker });
      } else { stem = null; question(tok.marker, tok.text, instruction, tf); }
    } else question(tok.marker, tok.text, stem ? stem.text : instruction, stem ? stem.tf : tf);
  });
  for (const q of entries) {
    if (q.kind !== "q") continue;
    q.options = q.options.filter(Boolean);
    if (q.options.length >= 2) q.type = "choice";
    else if (NEEDS_PICTURE.test(q.text) || q.text.replace(/[^\p{L}\p{N}]/gu, "").length < 2) q.type = "see";
    else if (q.tf) q.type = "tf";
    else q.type = "open";
    if (q.type !== "choice") q.options = [];
  }
  return entries;
}

// ---- teacher's answer key: the right answers a teacher has marked, for the unit on screen
const tidy = (text) => String(text).trim().split(/\s+/).join(" ");
const keyOf = (question, options) => [tidy(question), ...options.map(tidy)].join("¦");

async function loadKeys(unitId) {
  state.keys = new Map();
  try {
    const data = await (await api(`/api/teacher/answer-keys/${encodeURIComponent(unitId)}`)).json();
    if (state.unitId !== unitId) return;
    state.keys = new Map(data.keys.map((k) => [keyOf(k.question, k.options), k]));
  } catch (err) {
    if (err.status === 401) setKeyMode(false);                  // the PIN is missing or wrong
  }
  if (state.unitId === unitId && state.section) renderLessons();
}

function setKeyMode(on) {
  state.keyMode = on;
  sessionStorageSet("keyMode", on ? "1" : "0");
  document.querySelector(".key-banner")?.remove();
  if (on) {
    document.body.append(el("div", { class: "key-banner" }, icon("user"), el("span", {}, t("keyModeOn")),
      el("button", { class: "btn s", type: "button", onclick: () => { setKeyMode(false); if (state.view === "teacher") loadTeacher(); } }, t("turnOff"))));
    if (state.unitId) loadKeys(state.unitId);
  } else {
    state.keys = new Map();
    if (currentUnit() && state.section) renderLessons();
  }
}

/** The row a teacher sees under a question: tap the right option, or type the answer. */
function keyRow(q, options, shown, redraw) {
  const unit = currentUnit(), id = keyOf(q.text, options), saved = state.keys.get(id);
  const save = async (answer_index, answer) => {
    try {
      const body = { unit_id: unit.id, question: tidy(q.text), options: options.map(tidy), answer_index, answer };
      const res = await (await api("/api/teacher/answer-keys", { method: "PUT", body: JSON.stringify(body) })).json();
      if (res.saved) state.keys.set(id, { ...body, answer: answer || null }); else state.keys.delete(id);
    } catch (err) {
      alert(errorText(err));
    }
    redraw();
  };
  const by = saved?.set_by ? el("small", { class: "muted" }, `${saved.set_by}, ${new Date(saved.updated_at * 1000).toLocaleDateString()}`) : null;
  if (options.length) {
    return el("div", { class: "q-key" }, el("span", { class: "q-key-label" }, icon("user"), t("keyLabel")),
      shown.map((opt, j) => el("button", {
        class: `key-opt${saved?.answer_index === j ? " on" : ""}`, type: "button", "aria-pressed": String(saved?.answer_index === j),
        onclick: () => save(saved?.answer_index === j ? null : j, ""),
      }, q.type === "tf" ? opt : "ABCDE"[j])), by);
  }
  const input = el("input", { class: "q-input", type: "text", value: saved?.answer || "", maxlength: 300, "aria-label": t("keyLabel"),
    onkeydown: (e) => { if (e.key === "Enter") save(null, input.value.trim()); } });
  return el("div", { class: "q-key" }, el("span", { class: "q-key-label" }, icon("user"), t("keyLabel")), input,
    el("button", { class: "btn s primary", type: "button", onclick: () => save(null, input.value.trim()) }, t("save")),
    saved ? el("button", { class: "btn s", type: "button", onclick: () => save(null, "") }, t("clear")) : null, by);
}

// What the student has answered so far in this visit (not saved: the model's check can be repeated).
const answers = new Map();

function questionBox(q) {
  const unit = currentUnit();
  const id = `${state.section?.id}|${q.label}|${q.context.slice(0, 30)}|${q.text.slice(0, 80)}`;
  const st = answers.get(id) || { choice: null, text: "", result: null, revealed: false, busy: false, error: "" };
  answers.set(id, st);
  const box = el("div", { class: "qbox" });
  const options = q.type === "tf" ? ["True", "False"] : q.options;          // sent to the model in English
  const shown = q.type === "tf" ? [t("trueL"), t("falseL")] : q.options;

  const check = async () => {
    st.busy = true; st.error = ""; draw();
    try {
      const body = { unit_id: unit.id, question: q.text, context: q.context, section_id: state.section?.id || null, language: state.lang };
      if (options.length) Object.assign(body, { options, choice: st.choice }); else body.answer = st.text;
      st.result = await (await api("/api/check", { method: "POST", body: JSON.stringify(body) })).json();
    } catch (err) {
      st.error = errorText(err);
    }
    st.busy = false; draw();
  };

  function draw() {
    const r = st.result, locked = st.busy || !!r;
    const ready = options.length ? st.choice !== null : st.text.trim().length > 0;
    const judged = r && r.correct !== null && r.correct !== undefined;     // typed answers in words are not marked
    const byTeacher = r?.checked_by === "teacher";
    const sure = r?.checked_by === "calculator" || byTeacher;             // the model alone is right too rarely to say "wrong"
    box.className = `qbox${judged ? (r.correct ? " is-correct" : sure ? " is-wrong" : " is-unsure") : ""}`;
    const stemLine = el("p", { class: "q-stem" }, el("span", { class: "mk" }, q.label), el("span", {}, inline(q.text)));

    if (q.type === "see") {
      fill(box, stemLine, el("p", { class: "q-note" }, icon("image"), el("span", {}, t("needsPicture")),
        unit?.pdf && q.page ? el("button", { class: "btn s", type: "button", onclick: () => openPdf(unit, q.page) }, icon("file"), `${t("page")} ${q.page}`) : null));
      return;
    }

    const input = options.length
      ? el("div", { class: `q-opts${q.type === "tf" ? " tf" : ""}`, role: "radiogroup" }, shown.map((opt, j) => {
          const cls = r && j === st.choice ? (r.correct ? " good" : sure ? " bad" : " differs")
            : r && st.revealed && j === r.answer_index ? (sure ? " good" : " theirs") : "";
          return el("button", {
            class: `q-opt${cls}`, type: "button", role: "radio", "aria-checked": String(st.choice === j), disabled: locked,
            onclick: () => { st.choice = j; draw(); },
          }, q.type === "tf" ? null : el("i", {}, "ABCDE"[j]), el("span", {}, inline(opt)));
        }))
      : el("input", {
          class: "q-input", type: "text", value: st.text, placeholder: t("typeAnswer"), maxlength: 300, disabled: locked, "aria-label": t("typeAnswer"),
          oninput: (e) => { st.text = e.target.value; checkBtn.disabled = !st.text.trim(); },
          onkeydown: (e) => { if (e.key === "Enter" && st.text.trim()) check(); },
        });
    const checkBtn = el("button", { class: "btn primary s", type: "button", disabled: !ready, onclick: check }, t("check"));

    let feedback = null;
    if (st.busy) feedback = el("div", { class: "thinking" }, el("span", { class: "loader" }, el("i"), el("i"), el("i")), t("checking"));
    else if (st.error) feedback = el("p", { class: "error" }, st.error);
    else if (r) {
      const answerText = r.answer_index !== null && r.answer_index !== undefined ? shown[r.answer_index] : r.expected;
      const retry = el("button", { class: "btn s", type: "button", onclick: () => { Object.assign(st, { choice: null, text: "", result: null, revealed: false }); draw(); } }, icon("refresh"), t("tryAgain"));
      const meta = el("div", { class: "q-meta" }, (r.sources || []).map(sourceBadge), el("small", {}, t(r.checked_by === "calculator" ? "checkedByCalc" : byTeacher ? "checkedByTeacher" : "checkedByAI")));
      feedback = !judged
        ? el("div", { class: "q-feedback neutral" },
            el("strong", {}, icon("bulb"), t("compare")),
            el("p", {}, el("b", {}, `${t(byTeacher ? "answerIs" : "suggested")}: `), inline(String(answerText || ""))),
            r.explanation ? el("p", {}, inline(r.explanation)) : null,
            el("div", { class: "q-actions" }, retry), meta)
        : el("div", { class: `q-feedback ${r.correct ? "ok" : sure ? "no" : "warn"}` },
            el("strong", {}, icon(r.correct ? "check" : sure ? "x" : "bulb"),
              sure ? t(r.correct ? "correct" : "notQuite") : t(r.correct ? "agree" : "differs")),
            r.correct || st.revealed
              ? [!r.correct && answerText ? el("p", {}, el("b", {}, `${t(sure ? "answerIs" : "assistantAnswer")}: `), inline(String(answerText))) : null, r.explanation ? el("p", {}, inline(r.explanation)) : null]
              : r.hint ? el("p", {}, inline(r.hint)) : null,
            r.correct ? null : el("div", { class: "q-actions" }, retry,
              st.revealed ? null : el("button", { class: "btn s", type: "button", onclick: () => { st.revealed = true; draw(); } }, t(sure ? "showAnswer" : "showAssistant"))),
            meta);
    }
    fill(box, stemLine, options.length ? input : null,
      r || st.busy ? (options.length ? null : input) : el("div", { class: "q-row" }, options.length ? null : input, checkBtn),
      feedback,
      state.keyMode ? keyRow(q, options, shown, () => { st.result = null; st.revealed = false; draw(); }) : null);
  }
  draw();
  return box;
}

function renderEntries(entries) {
  return entries.map((e) =>
    e.kind === "q" ? questionBox(e)
      : e.kind === "part" ? renderParts([e.part])
        : el("p", { class: e.label ? "q-instruction" : "" }, e.label ? el("span", { class: "mk" }, e.label) : null, el("span", {}, inline(e.text))));
}

function renderBlock(block) {
  if (block.type === "question") return el("div", { class: "q-card" }, renderEntries([...block.intro, block.q]));
  if (block.type === "heading") return el("h3", {}, block.text);
  if (block.type === "page") return pageMark(block.page);
  if (block.type === "text") return el("div", {}, renderParts(block.parts));
  const label = (ico, text) => el("div", { class: "blk-label" }, icon(ico), text);
  const labels = {
    definition: () => label("bulb", block.title),
    example: () => label("pencil", block.title),
    solution: () => label("check", t("solution")),
    exercise: () => label("target", `${block.title} · ${t("tryIt")}`),
    activity: () => label("target", block.title),
    note: () => label("bulb", t("noteTitle")),
    goals: () => label("target", t("goalsTitle")),
  };
  const practice = block.type === "exercise" || block.type === "activity";
  const node = el("div", { class: `blk ${block.type === "solution" ? "example" : block.type}` }, labels[block.type](),
    practice ? renderEntries(exerciseEntries(block)) : renderParts(block.parts));
  if (block.solution?.length) {
    const solution = el("div", { class: "solution", hidden: true }, label("check", t("solution")), renderParts(block.solution));
    const toggle = el("button", { class: "btn solution-toggle", type: "button", "aria-expanded": "false" }, t("showSolution"));
    toggle.addEventListener("click", () => {
      solution.hidden = !solution.hidden;
      toggle.textContent = t(solution.hidden ? "showSolution" : "hideSolution");
      toggle.setAttribute("aria-expanded", String(!solution.hidden));
    });
    node.append(toggle, solution);
  }
  return node;
}

let endWatcher = null;

function renderReader() {
  const unit = currentUnit(), sec = state.section;
  const index = unit.sections.findIndex((s) => s.id === sec.id);
  const meta = unit.sections[index] || {};
  const prev = unit.sections[index - 1], next = unit.sections[index + 1];
  const words = sec.pages.reduce((n, p) => n + p.text.split(/\s+/).length, 0);
  const reader = el("article", { class: "reader", style: `--scale:${state.scale}` });
  const setScale = (delta) => {
    state.scale = Math.min(1.4, Math.max(0.85, +(state.scale + delta).toFixed(2)));
    localStorageSet("scale", state.scale);
    reader.style.setProperty("--scale", state.scale);
  };
  const end = el("div", { class: "reader-nav" },
    prev ? el("button", { class: "btn", onclick: () => go(unitHash(unit.id, "lessons", prev.id)) }, icon("left"), t("prev")) : el("span"),
    next ? el("button", { class: "btn primary", onclick: () => { markRead(sec.id); go(unitHash(unit.id, "lessons", next.id)); } }, t("next"), icon("right")) : null);

  fill(reader,
    el("div", { class: "reader-bar" },
      el("button", { class: "back-link", onclick: () => go(unitHash(unit.id)) }, icon("left"), t("allLessons")),
      el("div", { class: "font-ctl", role: "group", "aria-label": t("textSize") },
        el("button", { type: "button", "aria-label": `${t("textSize")} −`, onclick: () => setScale(-0.1) }, "A"),
        el("button", { type: "button", "aria-label": `${t("textSize")} +`, onclick: () => setScale(0.1) }, "A"))),
    el("header", { class: "reader-head" },
      el("span", { class: "eyebrow" }, t("lessonOf")(index + 1, unit.sections.length)),
      el("h2", {}, secLabel(sec)),
      el("div", { class: "meta" },
        unit.pdf && meta.first_page
          ? el("button", { class: "chip", style: "border:0", onclick: () => openPdf(unit, meta.first_page) }, icon("file"), `${t("openBook")} · ${meta.pages}`)
          : meta.pages ? el("span", { class: "chip" }, icon("book"), meta.pages) : null,
        el("span", { class: "chip" }, icon("clock"), t("minRead")(Math.max(1, Math.round(words / 160)))),
        el("button", { class: "chip", style: "border:0", onclick: () => { $("#question").value = t("explain")(sec.title); go(unitHash(unit.id, "ask")); } },
          icon("chat"), t("askAbout")))),
    el("div", { class: "content" }, parseSection(sec.pages).map(renderBlock)),
    end,
    next ? null : el("div", { class: "card finish" },
      el("div", { class: "emoji", "aria-hidden": "true" }, "🎉"),
      el("h3", {}, t("unitDoneTitle")), el("p", { class: "muted" }, t("unitDoneText")),
      el("div", { class: "actions" },
        el("button", { class: "btn primary", onclick: () => go(unitHash(unit.id, "quiz")) }, icon("quiz"), t("takeQuiz")),
        el("button", { class: "btn", onclick: () => go(unitHash(unit.id, "summary")) }, icon("layers"), t("seeSummary")))),
  );
  $("#lessons").replaceChildren(reader);

  // A lesson counts as read once the student has been on it a little while and reached the end.
  endWatcher?.disconnect();
  let seenEnd = false, longEnough = false;
  const maybeMark = () => { if (seenEnd && longEnough && state.section?.id === sec.id) markRead(sec.id); };
  endWatcher = new IntersectionObserver((entries) => { if (entries.some((e) => e.isIntersecting)) { seenEnd = true; maybeMark(); } });
  endWatcher.observe(end);
  setTimeout(() => { longEnough = true; maybeMark(); }, 8000);
  updateReadProgress();
}

// ------------------------------------------------- game mode: lesson as cards
/** Cut a lesson into small cards: one idea, one example or one question each. */
function buildCards(pages) {
  const cards = [];
  let context = null, page = null;
  const size = (part) => (part.kind === "p" ? part.text.length : part.kind === "list" ? part.items.reduce((n, it) => n + it.text.length + 4, 0) : 40);
  const letters = (parts) => parts.reduce((n, part) =>
    n + (part.kind === "p" ? part.text : part.kind === "list" ? part.items.map((it) => it.text).join("") : "xxxxxxxx").replace(/[^\p{L}\p{N}]/gu, "").length, 0);
  const push = (kind, block, extra = {}) => { if (letters(block.parts) + letters(block.solution || []) >= 8) cards.push({ kind, block, context, page, ...extra }); };
  const noPages = (parts) => (parts || []).filter((part) => { if (part.kind === "page") { page = part.page; return false; } return true; });

  for (const b of parseSection(pages)) {
    if (b.type === "page") { page = b.page; continue; }
    if (b.type === "heading") { context = b.text; continue; }
    if (b.type === "text") {
      let chunk = [], total = 0;
      const flush = () => { if (chunk.length) push("read", { type: "text", parts: chunk }); chunk = []; total = 0; };
      for (const part of b.parts) {
        if (total && total + size(part) > 420) flush();
        chunk.push(part); total += size(part);
      }
      flush();
    } else if (b.type === "exercise" || b.type === "activity") {
      // One card per question; the instructions travel with the question that follows them.
      let intro = [];
      for (const entry of exerciseEntries(b)) {
        if (entry.kind !== "q") { intro.push(entry); continue; }
        page = entry.page ?? page;
        cards.push({ kind: "try", block: { type: "question", title: b.title, q: entry, intro }, context, page, question: entry.label.replace(/[.)]+$/, "") });
        intro = intro.filter((e) => e.kind === "text" && !e.label).slice(-1);    // keep "State whether true or false" for the next ones
      }
      const rest = intro.filter((e) => e.kind !== "text" || !cards.length || cards[cards.length - 1].block.title !== b.title);
      if (rest.length) push("try", { type: b.type, title: b.title, parts: noPages(b.parts) });
    } else {
      push(b.type, { ...b, parts: noPages(b.parts), solution: b.solution ? noPages(b.solution) : undefined });
    }
  }
  return cards;
}

function cardLabel(card) {
  const b = card.block;
  if (card.kind === "read") return ["book", t("kindRead")];
  if (card.kind === "try") return ["target", card.question ? `${b.title} · ${card.question}` : b.title];
  if (card.kind === "definition") return ["bulb", b.title];
  if (card.kind === "example") return ["pencil", b.title];
  if (card.kind === "solution") return ["check", t("solution")];
  if (card.kind === "note") return ["bulb", t("noteTitle")];
  return ["target", t("goalsTitle")];
}

function renderCards() {
  const unit = currentUnit(), sec = state.section;
  if (state.cards?.sectionId !== sec.id) {
    state.cards = { sectionId: sec.id, list: buildCards(sec.pages) };
    state.cardIndex = Math.min(progress.cards?.[sec.id] || 0, state.cards.list.length);
  }
  const cards = state.cards.list, total = cards.length, i = state.cardIndex;
  const index = unit.sections.findIndex((s) => s.id === sec.id), next = unit.sections[index + 1];
  const move = (to) => {
    state.cardIndex = Math.max(0, Math.min(total, to));
    progress.cards = { ...(progress.cards || {}), [sec.id]: state.cardIndex >= total ? 0 : state.cardIndex };
    saveProgress();
    renderCards();
  };
  const top = el("div", { class: "game-top" },
    el("button", { class: "icon-btn", type: "button", "aria-label": t("allLessons"), title: t("allLessons"), onclick: () => go(unitHash(unit.id)) }, icon("x")),
    el("div", { class: "bar" }, el("i", { style: `width:${total ? (Math.min(i, total) / total) * 100 : 100}%` })),
    el("span", { class: "count" }, t("cardOf")(Math.min(i + 1, total), total)));

  if (i >= total) {                                              // finished the lesson
    markRead(sec.id);
    const done = el("div", { class: "gcard finish-card" },
      el("div", { class: "emoji", "aria-hidden": "true" }, "🎉"),
      el("h2", {}, t("lessonDone")), el("p", { class: "muted" }, t("lessonDoneText")(total)),
      el("div", { class: "actions" },
        next
          ? el("button", { class: "btn primary big", onclick: () => go(unitHash(unit.id, "lessons", next.id)) }, t("next"), icon("right"))
          : el("button", { class: "btn primary big", onclick: () => go(unitHash(unit.id, "quiz")) }, icon("quiz"), t("takeQuiz")),
        el("button", { class: "btn", onclick: () => move(0) }, icon("refresh"), t("readAgain")),
        el("button", { class: "btn", onclick: () => go(unitHash(unit.id)) }, t("allLessons"))));
    if (!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) {
      const colours = ["#4f46e5", "#c026d3", "#f59e0b", "#10b981", "#ef4444", "#0ea5e9"];
      done.append(el("div", { class: "confetti", "aria-hidden": "true" }, Array.from({ length: 36 }, (_, n) =>
        el("i", { style: `left:${Math.random() * 100}%;background:${colours[n % colours.length]};animation-delay:${Math.random() * 0.7}s` }))));
    }
    fill($("#lessons"), el("div", { class: "game" }, top, done));
    return;
  }

  const card = cards[i], [ico, label] = cardLabel(card);
  const body = renderBlock(card.block);
  const forward = el("button", { class: "btn primary big", type: "button", onclick: () => move(i + 1) }, t(card.kind === "try" ? "tried" : "gotIt"), icon("right"));
  fill($("#lessons"), el("div", { class: "game" },
    top,
    el("article", { class: `gcard kind-${card.kind}` },
      el("div", { class: "gcard-head" },
        el("span", { class: "gchip" }, icon(ico), label),
        card.page && unit.pdf
          ? el("button", { class: "chip", type: "button", style: "border:0", title: t("bookPage")(card.page), onclick: () => openPdf(unit, card.page) }, icon("file"), `${t("page")} ${card.page}`)
          : card.page ? el("span", { class: "chip" }, `${t("page")} ${card.page}`) : null),
      card.context ? el("p", { class: "gcontext" }, card.context) : null,
      el("div", { class: "content" }, body)),
    el("div", { class: "game-nav" },
      el("button", { class: "btn big", type: "button", disabled: i === 0, onclick: () => move(i - 1) }, icon("left"), el("span", {}, t("back"))),
      el("button", { class: "link", type: "button", onclick: () => { $("#question").value = t("explain")((card.context || sec.title).replace(/^[\dA-Z.]+\s+/, "")); go(unitHash(unit.id, "ask")); } },
        icon("chat"), el("span", {}, t("askCard"))),
      forward)));
  updateReadProgress();
}

// Arrow keys move between cards; swiping does the same on tablets.
document.addEventListener("keydown", (e) => {
  if (state.mode !== "play" || state.view !== "unit" || state.tab !== "lessons" || !state.section) return;
  if (document.querySelector(".pdf-overlay") || /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
  if (e.key === "ArrowRight") document.querySelector(".game-nav .btn.primary")?.click();
  if (e.key === "ArrowLeft") document.querySelector(".game-nav .btn:not(.primary):not(:disabled)")?.click();
});
let swipeStart = null;
$("#lessons").addEventListener("touchstart", (e) => { swipeStart = e.touches.length === 1 ? { x: e.touches[0].clientX, y: e.touches[0].clientY } : null; }, { passive: true });
$("#lessons").addEventListener("touchend", (e) => {
  if (!swipeStart || state.mode !== "play" || !state.section) return;
  const dx = e.changedTouches[0].clientX - swipeStart.x, dy = e.changedTouches[0].clientY - swipeStart.y;
  swipeStart = null;
  if (Math.abs(dx) < 70 || Math.abs(dx) < Math.abs(dy) * 2) return;
  if (dx < 0) document.querySelector(".game-nav .btn.primary")?.click();
  else document.querySelector(".game-nav .btn:not(.primary):not(:disabled)")?.click();
}, { passive: true });

function updateReadProgress() {
  const reading = state.view === "unit" && state.tab === "lessons" && state.section && state.mode !== "play";
  const room = document.documentElement.scrollHeight - window.innerHeight;
  $("#readProgress").style.width = reading && room > 0 ? `${Math.min(100, (window.scrollY / room) * 100)}%` : "0";
}
window.addEventListener("scroll", updateReadProgress, { passive: true });

// ------------------------------------------------------------------ summary
let mermaidCount = 0;

function renderSummary() {
  const box = $("#summary");
  if (state.summary) { drawSummary(state.summary); return; }
  box.replaceChildren(
    el("div", { class: "card intro" },
      el("div", { class: "art" }, icon("layers")),
      el("h2", {}, t("summaryIntroTitle")), el("p", {}, t("summaryIntroText")),
      el("button", { class: "btn primary big", onclick: () => loadSummary(false) }, t("showSummary"))),
  );
}

async function loadSummary(refresh) {
  if (state.summaryBusy) return;
  const unitId = state.unitId, lang = state.lang;
  const wait = waitBox([t("summaryLoading")], t("summaryWait"));
  state.summaryBusy = true;
  $("#summary").replaceChildren(wait.node);
  try {
    const url = `/api/units/${encodeURIComponent(unitId)}/summary?language=${lang}${refresh ? "&refresh=true" : ""}`;
    const summary = await (await api(url)).json();
    if (state.unitId !== unitId) return;
    state.summaryBusy = false;
    if (state.lang === lang) state.summary = summary;
    renderSummary();
  } catch (err) {
    if (state.unitId !== unitId) return;
    state.summaryBusy = false;
    renderSummary();
    $("#summary").append(el("p", { class: "error", style: "text-align:center" }, errorText(err)));
  } finally {
    wait.stop();
  }
}

async function drawSummary(s) {
  const map = el("div", { class: "card concept-map" });
  const title = (text, hint) => el("div", { class: "block-title" }, el("h2", {}, text), hint ? el("small", {}, hint) : null);
  const topics = (s.topics || []).filter((tp) => tp.key_ideas?.length);
  const formulas = s.formulas || [], terms = s.key_terms || [];

  $("#summary").replaceChildren(el("div", { class: "summary" },
    el("div", { class: "summary-top" },
      el("span", { class: "eyebrow" }, s.unit)),
    s.overview ? el("p", { class: "overview" }, s.overview) : null,
    topics.length
      ? el("section", {}, title(t("bigIdeas")),
          el("div", { class: "cards" }, topics.map((tp, i) =>
            el("div", { class: "card idea" },
              el("span", { class: "num" }, i + 1), el("h4", {}, tp.title),
              el("ul", {}, tp.key_ideas.map((idea) => el("li", {}, idea))), el("div", {}, sourceBadge(tp))))))
      : null,
    el("section", {}, title(t("conceptMap")), map),
    terms.length
      ? el("section", {}, title(t("terms"), t("tapToFlip")),
          el("div", { class: "cards" }, terms.map((k) => {
            const card = el("button", { class: "flip", type: "button", "aria-pressed": "false" },
              el("span", { class: "flip-inner" },
                el("span", { class: "flip-face flip-front" }, k.term, el("small", {}, k.section ? `§ ${k.section}` : "")),
                el("span", { class: "flip-face flip-back" }, k.meaning)));
            card.addEventListener("click", () => card.setAttribute("aria-pressed", String(card.getAttribute("aria-pressed") !== "true")));
            return card;
          })))
      : null,
    formulas.length
      ? el("section", {}, title(t("formulas")),
          el("div", { class: "cards" }, formulas.map((f) =>
            el("div", { class: "card formula-card" }, el("strong", {}, f.name), el("div", { class: "formula" }, f.formula),
              el("span", { class: "muted" }, f.meaning), el("div", {}, sourceBadge(f))))))
      : null,
    s.worked_example ? el("section", {}, title(t("example")), workedExample(s.worked_example)) : null,
  ));

  const dark = state.theme === "dark";
  mermaid.initialize({
    startOnLoad: false, securityLevel: "strict", theme: "base", flowchart: { htmlLabels: true },
    themeVariables: dark
      ? { darkMode: true, background: "#171a2c", primaryColor: "#26264a", primaryTextColor: "#eceef8", primaryBorderColor: "#8b85ff", lineColor: "#9096b5", fontFamily: "system-ui, sans-serif" }
      : { primaryColor: "#eceafe", primaryTextColor: "#12142b", primaryBorderColor: "#4f46e5", lineColor: "#6b7191", fontFamily: "system-ui, sans-serif" },
  });
  try {
    const { svg } = await mermaid.render(`cmap${++mermaidCount}`, s.concept_map);
    map.innerHTML = svg; // generated by Mermaid from escaped labels (securityLevel: strict)
  } catch {
    map.closest("section").remove(); // the same ideas are already shown as cards above
  }
}

function workedExample(ex) {
  const steps = ex.steps || [];
  let shown = 0;
  const list = el("ol", { class: "steps" });
  const more = el("button", { class: "btn primary", type: "button" }, t("nextStep"));
  const box = el("div", { class: "card worked" }, el("p", { class: "problem" }, ex.problem), list, more, el("div", {}, sourceBadge(ex)));
  more.addEventListener("click", () => {
    if (shown < steps.length) list.append(el("li", {}, el("span", {}, steps[shown++])));
    if (shown >= steps.length) {
      if (ex.answer) more.before(el("p", { class: "answer" }, `${t("answer")}: ${ex.answer}`));
      more.remove();
    }
  });
  if (!steps.length) more.click();
  return box;
}

// ---------------------------------------------------------------------- ask
function renderAskEmpty(reset) {
  const messages = $("#messages");
  if (!reset && messages.querySelector(".msg-row")) return;
  const unit = currentUnit();
  $("#newChatBtn").hidden = !state.chat.length;
  $("#newChatBtn").title = t("newChat");
  $("#newChatBtn").setAttribute("aria-label", t("newChat"));
  const ideas = unit.sections.filter((s) => s.title.length <= 44 && !/summary|review|exercise/i.test(s.title)).slice(0, 4);
  messages.replaceChildren(
    el("div", { class: "ask-empty" },
      el("div", { class: "art" }, icon("chat")),
      el("h2", {}, t("askTitle")), el("p", {}, t("askHint")),
      ideas.length ? el("span", { class: "eyebrow" }, t("tryAsking")) : null,
      el("div", { class: "suggest" }, ideas.map((s) =>
        el("button", { type: "button", onclick: () => { $("#question").value = t("explain")(s.title.toLowerCase()); $("#askForm").requestSubmit(); } },
          t("explain")(s.title.toLowerCase()))))),
  );
}

$("#askForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const input = $("#question");
  const question = input.value.trim();
  const unitId = state.unitId;
  if (!question || !unitId) return;
  input.value = "";
  const messages = $("#messages");
  messages.querySelector(".ask-empty")?.remove();
  messages.append(el("div", { class: "msg-row user" }, el("div", { class: "msg user" }, question)));

  const body = el("div", { class: "body" },
    el("div", { class: "thinking" }, el("span", { class: "loader" }, el("i"), el("i"), el("i")), t("thinking")));
  const sources = el("div", { class: "sources" });
  const answer = el("div", { class: "msg bot" }, body, sources);
  messages.append(el("div", { class: "msg-row" }, el("span", { class: "avatar", "aria-hidden": "true" }, "∑"), answer));
  messages.scrollTop = messages.scrollHeight;
  const submit = $("#askForm .send-btn");
  submit.disabled = true;

  let text = "";
  const show = (value) => { text = value; rich(body, text); answer.classList.toggle("typing", true); };
  try {
    const res = await api("/api/ask", { method: "POST", body: JSON.stringify({ unit_id: unitId, question, language: state.lang, history: state.chat.slice(-2) }) });
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop();
      for (const line of lines) {
        if (!line.trim()) continue;
        const ev = JSON.parse(line);
        if (ev.type === "sources") {
          fill(sources, ev.sources.length ? [el("span", { class: "muted" }, t("sources"), " "), ev.sources.map(sourceBadge)] : []);
        } else if (ev.type === "token") {
          show(text + ev.text);
        } else if (ev.type === "done") {
          if (!ev.answered) answer.classList.add("not-found");
          else if (state.unitId === unitId && text.trim()) state.chat.push({ question, answer: text.trim().slice(0, 2500) });
          $("#newChatBtn").hidden = !state.chat.length;
        } else if (ev.type === "error") {
          show(t("modelDown"));
          answer.classList.add("not-found");
        }
        messages.scrollTop = messages.scrollHeight;
      }
    }
  } catch (err) {
    show(errorText(err));
    answer.classList.add("not-found");
  } finally {
    if (!text) show("…");
    answer.classList.remove("typing");
    submit.disabled = false;
    if (state.tab === "ask") input.focus();
  }
});

$("#newChatBtn").addEventListener("click", () => {
  state.chat = [];
  renderAskEmpty(true);
  $("#question").focus();
});

// --------------------------------------------------------------------- quiz
function renderQuiz() {
  const box = $("#quiz");
  if (state.quizResult) { drawResult(box); return; }
  if (state.quiz) { drawQuestion(box); return; }
  const best = progress.best[state.unitId];
  box.replaceChildren(
    el("div", { class: "card intro" },
      el("div", { class: "art" }, icon("quiz")),
      el("h2", {}, t("quizIntroTitle")), el("p", {}, t("quizIntroText")),
      best !== undefined ? el("span", { class: "chip good" }, t("bestQuiz")(best)) : null,
      el("button", { class: "btn primary big", onclick: startQuiz }, t("startQuiz"))),
  );
}

async function startQuiz() {
  if (state.quizBusy) return;
  const unitId = state.unitId;
  const wait = waitBox(t("quizSteps"), t("quizWait"));
  state.quizBusy = true;
  state.quiz = null; state.quizResult = null;
  $("#quiz").replaceChildren(wait.node);
  try {
    const res = await api("/api/quizzes", { method: "POST", body: JSON.stringify({ unit_id: unitId, language: state.lang }) });
    const quiz = await res.json();
    if (state.unitId !== unitId) return;
    state.quizBusy = false;
    if (!quiz.questions?.length) throw new Error(t("noQuestions"));
    state.quiz = quiz;
    state.quizAnswers = quiz.questions.map(() => null);
    state.quizIndex = 0;
    renderQuiz();
  } catch (err) {
    if (state.unitId !== unitId) return;
    state.quizBusy = false;
    renderQuiz();
    $("#quiz").append(el("p", { class: "error", style: "text-align:center" }, errorText(err)));
  } finally {
    wait.stop();
  }
}

function drawQuestion(box) {
  const quiz = state.quiz, i = state.quizIndex, q = quiz.questions[i], total = quiz.questions.length;
  const last = i === total - 1;
  const forward = el("button", { class: "btn primary", type: "button", disabled: state.quizAnswers[i] === null },
    last ? t("submit") : t("nextQuestion"), last ? null : icon("right"));
  forward.addEventListener("click", async () => {
    if (!last) { state.quizIndex++; renderQuiz(); return; }
    forward.disabled = true;
    try {
      // A quiz on a unit the teacher set as quiz work counts for that work.
      const work = state.work.find((w) => w.kind === "quiz" && w.unit?.id === state.unitId);
      const body = { answers: state.quizAnswers, assignment_id: work?.id || null };
      const res = await api(`/api/quizzes/${quiz.quiz_id}/submit`, { method: "POST", body: JSON.stringify(body) });
      state.quizResult = await res.json();
      const pct = Math.round((state.quizResult.score / state.quizResult.total) * 100);
      progress.best[state.unitId] = Math.max(progress.best[state.unitId] ?? 0, pct);
      saveProgress();
      if (work) loadWork().catch(() => {});
      renderQuiz();
      window.scrollTo(0, 0);
    } catch (err) {
      forward.disabled = false;
      box.append(el("p", { class: "error" }, errorText(err)));
    }
  });

  box.replaceChildren(el("div", { class: "quiz-wrap" },
    quiz.language && quiz.language !== state.lang ? el("p", { class: "muted", style: "margin-bottom:10px" }, t("quizInEnglish")) : null,
    el("div", { class: "quiz-top" },
      el("span", {}, t("questionOf")(i + 1, total)),
      el("div", { class: "bar" }, el("i", { style: `width:${((i + 1) / total) * 100}%` }))),
    el("div", { class: "card q-card" },
      el("p", { class: "q-text" }, q.question),
      el("div", { class: "options", role: "radiogroup" }, q.options.map((opt, j) =>
        el("label", { class: "option" },
          el("input", { type: "radio", name: "answer", value: j, checked: state.quizAnswers[i] === j,
            onchange: () => { state.quizAnswers[i] = j; forward.disabled = false; } }),
          el("span", { class: "letter" }, "ABCDEF"[j] || j + 1),
          el("span", {}, opt)))),
      el("div", {}, sourceBadge(q.source)),
      el("div", { class: "quiz-nav" },
        i > 0 ? el("button", { class: "btn", type: "button", onclick: () => { state.quizIndex--; renderQuiz(); } }, icon("left"), t("back")) : el("span"),
        forward)),
  ));
}

function drawResult(box) {
  const quiz = state.quiz, result = state.quizResult;
  const pct = result.total ? result.score / result.total : 0;
  const R = 62, C = 2 * Math.PI * R;
  const ring = el("div", { class: `ring${pct >= 0.8 ? " good" : ""}` });
  // Fixed markup; the only variable parts are numbers computed above.
  ring.innerHTML = `<svg viewBox="0 0 150 150"><circle class="track" cx="75" cy="75" r="${R}"/><circle class="value" cx="75" cy="75" r="${R}" stroke-dasharray="${C}" stroke-dashoffset="${C}"/></svg>`;
  ring.append(el("b", {}, `${result.score}/${result.total}`));
  requestAnimationFrame(() => requestAnimationFrame(() => { ring.querySelector(".value").style.strokeDashoffset = C * (1 - pct); }));

  const head = el("div", { class: "card result" },
    ring,
    el("h2", {}, t(pct >= 0.8 ? "resultGreat" : pct >= 0.5 ? "resultGood" : "resultTry")),
    el("p", { class: "muted" }, t("score")(result.score, result.total)),
    el("div", { class: "actions" },
      el("button", { class: "btn primary", onclick: startQuiz }, icon("refresh"), t("newQuiz")),
      el("button", { class: "btn", onclick: () => go(unitHash(state.unitId)) }, icon("book"), t("reviewLessons"))));
  if (pct >= 0.8 && !window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) {
    const colours = ["#4f46e5", "#c026d3", "#f59e0b", "#10b981", "#ef4444", "#0ea5e9"];
    head.append(el("div", { class: "confetti", "aria-hidden": "true" }, Array.from({ length: 36 }, (_, n) =>
      el("i", { style: `left:${Math.random() * 100}%;background:${colours[n % colours.length]};animation-delay:${Math.random() * 0.7}s` }))));
  }

  box.replaceChildren(el("div", { class: "quiz-wrap" },
    head,
    el("h3", { style: "margin:0 0 12px" }, t("reviewTitle")),
    el("div", { class: "review" }, quiz.questions.map((q, i) => {
      const r = result.results[i] || {};
      return el("div", { class: "card review-item" },
        el("p", { class: "q-text" }, el("span", { class: `mark${r.correct ? " ok" : ""}` }, icon(r.correct ? "check" : "x")), el("span", {}, `${i + 1}. ${q.question}`)),
        q.options.map((opt, j) => {
          const correct = j === r.answer_index, chosen = j === r.chosen;
          return el("div", { class: `opt${correct ? " correct" : chosen ? " wrong" : ""}` },
            el("span", {}, opt),
            correct ? el("small", {}, t("correctAnswer")) : chosen ? el("small", {}, t("yourAnswer")) : null);
        }),
        r.explanation ? el("p", { class: "explanation" }, r.explanation) : null,
        el("div", {}, sourceBadge(q.source)));
    })),
  ));
}

// ------------------------------------------------------------------ teacher
$("#pinForm").addEventListener("submit", (e) => {
  e.preventDefault();
  state.pin = $("#pin").value;
  localStorageSet("pin", state.pin);
  loadTeacher();
});

async function loadTeacher() {
  const box = $("#teacher");
  if (!box.children.length) box.replaceChildren(el("div", { class: "loader" }, el("i"), el("i"), el("i")));
  try {
    const data = await (await api("/api/teacher/overview")).json();
    $("#pinForm").classList.add("hidden");
    const sum = (key) => data.units.reduce((n, u) => n + (u[key] || 0), 0);
    const attempts = sum("quiz_attempts");
    const average = attempts
      ? Math.round(data.units.reduce((n, u) => n + (u.quiz_average ?? 0) * u.quiz_attempts, 0) / attempts)
      : null;
    const stat = (value, label) => el("div", { class: "card stat" }, el("b", {}, value), el("span", {}, label));
    const newSummary = (u) => {
      const btn = el("button", { class: "btn s", type: "button" }, icon("refresh"), t("regenerate"));
      btn.addEventListener("click", async () => {
        btn.disabled = true;
        btn.replaceChildren(el("span", { class: "loader" }, el("i"), el("i"), el("i")), t("summaryWriting"));
        try {
          await api(`/api/units/${encodeURIComponent(u.id)}/summary?language=${state.lang}&refresh=true`);
          if (state.unitId === u.id) { state.summary = null; renderSummary(); }
          btn.replaceChildren(icon("check"), t("summaryDone"));
        } catch (err) {
          btn.replaceChildren(icon("x"), errorText(err));
        }
        btn.disabled = false;
      });
      return btn;
    };
    box.replaceChildren(
      el("div", { class: "card key-mode" },
        el("div", {}, el("h3", {}, t("keyMode")), el("p", { class: "muted" }, t("keyModeHint"))),
        el("label", { class: "switch" },
          el("input", { type: "checkbox", checked: state.keyMode, "aria-label": t("keyMode"), onchange: (e) => setKeyMode(e.target.checked) }), el("i"))),
      el("div", { class: "stats" },
        stat(sum("questions"), t("statQuestions")), stat(sum("unanswered"), t("notFound")),
        stat(attempts, t("attempts")), stat(average === null ? "–" : `${average}%`, t("average"))),
      el("div", { class: "card table-wrap" },
        el("table", {},
          el("thead", {}, el("tr", {},
            el("th", {}, t("visible")), el("th", {}, t("unit")), el("th", { class: "num" }, t("questions")),
            el("th", { class: "num" }, t("notFound")), el("th", { class: "num" }, t("attempts")), el("th", { class: "num" }, t("average")), el("th", {}, t("summaryCol")),
          )),
          el("tbody", {},
            data.units.map((u) =>
              el("tr", {},
                el("td", {},
                  el("label", { class: "switch" },
                    el("input", {
                      type: "checkbox", checked: !u.hidden, "aria-label": `${t("visible")}: ${u.title}`,
                      onchange: async (e) => {
                        await api("/api/teacher/visibility", { method: "POST", body: JSON.stringify({ unit_id: u.id, hidden: !e.target.checked }) });
                        await loadLibrary();
                      },
                    }),
                    el("i"))),
                el("td", {},
                  el("b", {}, `${t("grade")} ${u.grade} · ${u.title}`),
                  u.top_questions.length
                    ? el("div", {}, el("small", { class: "muted" }, t("topQuestions")),
                        el("ol", { class: "top-q" }, u.top_questions.map((q) =>
                          el("li", {}, `${q.question} (${q.count})`, q.answered ? null : el("span", { class: "badge-bad" }, ` · ${t("notFound")}`)))))
                    : el("div", {}, el("small", { class: "muted" }, t("noData"))),
                ),
                el("td", { class: "num" }, u.questions),
                el("td", { class: "num" }, u.unanswered),
                el("td", { class: "num" }, u.quiz_attempts),
                el("td", { class: "num" }, u.quiz_average === null ? "–" : `${u.quiz_average}%`),
                el("td", {}, newSummary(u)),
              ),
            ),
          ),
        ),
      ),
    );
  } catch (err) {
    if (err.status === 401) {
      $("#pinForm").classList.remove("hidden");
      box.replaceChildren();
    } else {
      box.replaceChildren(el("p", { class: "error" }, errorText(err)));
    }
  }
}


// ------------------------------------------------------------ class and sign-in
async function loadClasses() {
  try {
    const data = await (await api("/api/student/classes", { headers: {} })).json();
    state.classes = data.classes;
    state.studentMode = data.student_mode;
  } catch { state.classes = []; }
  if (state.classId && !state.classes.some((c) => c.id === state.classId)) setClass("");
}

function setClass(id) {
  if (id !== state.classId) state.grade = null;
  state.classId = id;
  localStorageSet("classId", id);
  if (!id) setStudent(null, null);
}

function setStudent(token, student) {
  state.studentToken = token || "";
  state.student = student;
  sessionStorageSet("studentToken", state.studentToken);
  localStorageSet("student", JSON.stringify(student));
  renderWho();
}

async function loadWork() {
  state.work = [];
  if (!state.classId && !state.studentToken) return;
  try {
    const home = await (await api("/api/student/home")).json();
    state.work = home.assignments;
    // Lessons finished on another computer count here too.
    home.completed_sections.forEach((id) => { progress.read[id] = 1; });
    saveProgress();
  } catch { /* the page still works without class work */ }
}

/** The top-bar chip: class and student, opens the class picker. */
function renderWho() {
  const btn = $("#classBtn");
  const cls = state.classes.find((c) => c.id === state.classId);
  btn.hidden = !state.classes.length;
  fill(btn, icon("user"), el("span", {}, cls ? (state.student ? `${cls.label} · ${state.student.name}` : cls.label) : t("changeClass")));
}

async function signOutStudent() {
  await api("/api/student/logout", { method: "POST" }).catch(() => {});
  setStudent(null, null);
}

/** Choose a class; in PIN mode then a name and the PIN. */
async function renderClassPicker(classId) {
  const box = $("#classPicker");
  const signIn = state.studentMode === "signed_in";
  if (!classId || !state.classes.some((c) => c.id === classId)) {
    fill(box,
      el("div", { class: "picker-head" }, el("h1", {}, t("chooseClass")), el("p", { class: "muted" }, t("chooseClassHint"))),
      el("div", { class: "class-grid" }, state.classes.map((c) =>
        el("button", { class: `class-tile${c.id === state.classId ? " current" : ""}`, onclick: async () => {
          if (state.studentToken) await signOutStudent();
          setClass(c.id);
          sessionStorageSet("noClass", "");
          if (signIn) { go(`#class/${c.id}`); return; }
          renderWho();
          await loadLibrary();
          go("#");
        } }, c.label))),
      state.studentToken ? el("button", { class: "link", onclick: async () => { await signOutStudent(); await loadLibrary(); renderClassPicker(); } }, t("signOut")) : null,
      el("button", { class: "link muted-link", onclick: async () => {
        if (state.studentToken) await signOutStudent();
        setClass("");
        sessionStorageSet("noClass", "1");
        renderWho();
        await loadLibrary();
        go("#");
      } }, t("noClass")));
    return;
  }
  const cls = state.classes.find((c) => c.id === classId);
  let roster = [];
  try {
    roster = (await (await api(`/api/student/classes/${classId}/roster`)).json()).students;
  } catch (err) {
    fill(box, el("p", { class: "error" }, errorText(err)));
    return;
  }
  const skip = el("button", { class: "link muted-link", onclick: async () => { renderWho(); await loadLibrary(); go("#"); } }, t("skipSignIn"));
  fill(box,
    el("a", { class: "back-link", href: "#class" }, icon("left"), el("span", {}, t("changeClass"))),
    el("div", { class: "picker-head" }, el("h1", {}, `${cls.label} · ${t("findName")}`)),
    el("div", { class: "name-list" }, roster.map((s) =>
      el("button", { class: "name-btn", onclick: () => pinPad(box, cls, s) },
        el("span", { class: "num" }, s.roster_no), el("span", {}, s.full_name)))),
    skip);
}

function pinPad(box, cls, student) {
  let pin = "";
  const dots = el("div", { class: "pin-dots", "aria-live": "polite" });
  const error = el("p", { class: "error", role: "alert" });
  const draw = () => fill(dots, [0, 1, 2, 3].map((i) => el("i", { class: i < pin.length ? "on" : "" })));
  const submit = async () => {
    try {
      const res = await (await api("/api/student/login", { method: "POST", headers: {},
        body: JSON.stringify({ class_id: cls.id, student_id: student.id, pin }) })).json();
      setStudent(res.token, { name: res.student.full_name.split(" ")[0], classLabel: cls.label });
      await loadLibrary();
      go("#");
    } catch (err) {
      pin = ""; draw();
      error.textContent = err.message;
    }
  };
  const press = (d) => {
    error.textContent = "";
    if (d === "⌫") pin = pin.slice(0, -1); else if (pin.length < 4) pin += d;
    draw();
    if (pin.length === 4) submit();
  };
  const onKey = (e) => {
    if (!box.contains(dots)) { document.removeEventListener("keydown", onKey); return; }
    if (/^[0-9]$/.test(e.key)) press(e.key); else if (e.key === "Backspace") press("⌫");
  };
  document.addEventListener("keydown", onKey);
  draw();
  fill(box,
    el("button", { class: "back-link", onclick: () => renderClassPicker(cls.id) }, icon("left"), el("span", {}, t("notYou"))),
    el("div", { class: "picker-head" }, el("h1", {}, student.full_name), el("p", { class: "muted" }, `${t("enterPin")} · ${t("pinHint")}`)),
    dots, error,
    el("div", { class: "pin-pad" }, ["1", "2", "3", "4", "5", "6", "7", "8", "9", "", "0", "⌫"].map((d) =>
      d ? el("button", { type: "button", "aria-label": d === "⌫" ? "Delete" : d, onclick: () => press(d) }, d) : el("span"))));
}

/** "Work from your teacher" on the home page. */
function renderWork() {
  if (!state.work.length) return null;
  return el("section", { class: "work card" },
    el("h2", {}, t("yourWork")),
    el("ul", {}, state.work.map((w) => {
      const done = w.status?.done;
      const target = w.kind === "quiz" ? unitHash(w.unit.id, "quiz") : unitHash(w.unit.id, "lessons", w.section?.id);
      const due = w.due_on ? (state.lang === "am" ? w.due_on.label_am : w.due_on.label_en) : "";
      return el("li", {}, el("button", { class: `work-item${done ? " done" : ""}`, onclick: () => go(target), disabled: !unitById(w.unit?.id) },
        el("span", { class: `chip ${w.kind === "quiz" ? "accented" : ""}` }, w.kind === "quiz" ? t("workQuiz") : t("workRead")),
        el("span", { class: "grow" }, el("strong", {}, w.title),
          el("small", { class: "muted" }, [w.note, due ? t("due")(due) : ""].filter(Boolean).join(" · "))),
        done ? el("span", { class: "chip good" }, w.status.total ? `${w.status.best_score}/${w.status.total}` : t("done")) : icon("right")));
    })));
}

// --------------------------------------------------------------------- boot
function renderStatus() {
  const pill = $("#status"), health = state.health;
  if (!health) return;
  const up = !!health.model?.running;
  pill.hidden = false;
  pill.classList.toggle("down", !up);
  $("#statusText").textContent = up ? t("ready") : t("modelDown");
  pill.title = `${health.units} units · ${health.passages} passages${health.model ? ` · ${health.model.chat_model}` : ""}`;
}

/** A scanned sign-in card opens "#card=class.student.pin". */
async function signInWithCard() {
  const [classId, studentId, pin] = location.hash.startsWith("#card=") ? location.hash.slice(6).split(".") : [];
  if (!pin) return;
  history.replaceState(null, "", location.pathname);           // the PIN does not stay in the address bar
  const cls = state.classes.find((c) => c.id === classId);
  try {
    if (state.studentToken) await signOutStudent();
    const res = await (await api("/api/student/login", { method: "POST", body: JSON.stringify({ class_id: classId, student_id: studentId, pin }) })).json();
    setClass(classId);
    sessionStorageSet("noClass", "");
    setStudent(res.token, { name: res.student.full_name.split(" ")[0], classLabel: cls?.label || "" });
  } catch { location.hash = "#class"; }                         // an old card: choose the name and type the PIN
}
window.addEventListener("hashchange", () => { if (location.hash.startsWith("#card=")) location.reload(); });

async function boot() {
  document.querySelectorAll("[data-icon]").forEach((n) => n.prepend(icon(n.dataset.icon)));
  applyTheme();
  applyLanguage();
  applyMode();
  if (state.keyMode) setKeyMode(true);
  try {
    await loadClasses();
    await signInWithCard();
    renderWho();
    const choosing = state.classes.length && !state.classId && !sessionStorageGet("noClass");
    if (choosing && !location.hash.startsWith("#teacher")) location.hash = "#class";
    await loadLibrary();
    route();
    state.health = await (await api("/api/health")).json();
    renderStatus();
    $("#staffLink").href = state.health.school_configured ? "/admin" : "#teacher";
  } catch (err) {
    $("#home").replaceChildren(el("p", { class: "error" }, errorText(err)));
  }
}
boot();
