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
    joinGroup: "Join a tutoring group", groupCodeHint: "Type the code your tutor gave you.", groupCode: "Group code", find: "Find",
    withTutor: (name) => `with ${name}`, join: "Join",
    username: "Username", password: "Password", signIn: "Sign in", signOut: "Sign out", skipSignIn: "Use without signing in",
    signInHint: "Type the student ID and password from your card. Teachers: your username.", idOrUsername: "Student ID or username",
    forgotPassword: "Forgot your password? Ask your teacher for a new card.", studentId: "Student ID",
    choosePassword: "Choose your own password", choosePasswordHint: "At least 6 characters, not your student ID. Only you should know it.",
    currentPassword: "Password from your card", newPassword: "New password", repeatPassword: "New password again",
    passwordsDiffer: "The two passwords are not the same.", savePassword: "Save password", changePassword: "Change password",
    whereYouLearn: "Where you learn", groupLabel: "Tutoring group",
    signInAgain: "Please sign in again.", classGone: "Your class is not in this year's list. Choose it again.",
    yourWork: "Work from your teacher", workRead: "Read", workQuiz: "Quiz", workExercises: "Exercises", triedOf: (i, n) => `${i} of ${n} tried`, openLesson: "Open the lesson", allTried: "You tried them all. Well done!", due: (d) => `Due ${d}`, done: "Done",
    srTitle: "Smart review", srHint: (n) => `${n} ${n === 1 ? "question" : "questions"} you missed before. Try again today.`, srGo: "Start", srNone: "Nothing to review today. Well done!",
    srLater: (n) => `${n} more will come back in a few days.`, srLearned: (n) => `${n} learned for good.`, srHow: "A question you miss comes back after 1, 3 and 7 days. Get it right each time and it is learned.",
    srNext: "Next", srLast: "Finish", srDone: "Review finished", srScore: (r, n) => `${r} of ${n} right`, srNowLearned: "Learned! It will not come back.", srSoon: "It will come back in a few days.", srSkip: "Skip",
    srSignIn: "Sign in to review the questions you missed.", srMore: (n) => `${n} more are waiting. Do another round?`, srAgain: "Another round",
    tnTitle: "Notes from your teacher", plNote: () => "Your teacher wrote you a note", plNoteN: (n) => `${n} new notes from your teacher`,
    keys: "Maths keys", keySquare: "squared", keyCube: "cubed", keyRoot: "square root", keyCubeRoot: "cube root", keyFraction: "fraction", keyTimes: "times", keyDivide: "divided by", keyMinus: "minus", keyPower: "to the power of", keyPi: "pi", keyIn: "is in the set", keyNotIn: "is not in the set", keySubset: "is a subset of", keyUnion: "union", keyMeet: "intersection", keyEmpty: "empty set", keyBraces: "set brackets", keyBrackets: "brackets", keyLessEqual: "less than or equal", keyMoreEqual: "greater than or equal", keyDegree: "degrees",
    againTitle: "Try again", againHint: (n) => `${n} ${n === 1 ? "exercise" : "exercises"} you got wrong. Answer them right to clear them.`, againUnit: (n) => `${n} to try again`, againGo: "Practise", againDone: "All cleared. Well done!", againNone: "Nothing to try again in this unit.",
    liveJoin: "Join the live quiz", liveHint: "Your teacher shows the code on the board.", liveCode: "Code on the board", liveName: "Your name",
    liveJoinBtn: "Join", liveIn: (n) => `You're in, ${n}!`, liveWait: "Look at the board. The quiz starts soon.", liveQ: (i, n) => `Question ${i} of ${n}`,
    liveSent: "Answer sent. Wait for the others.", liveRight: "Right!", liveWrong: "Not this time", liveNone: "Time is up",
    livePlace: (r, n) => `Place ${r} of ${n}`, livePoints: (p) => `${p} points`, liveOver: "The quiz is over!", liveRightCount: (c, n) => `${c} of ${n} right`,
    liveSeeAnswers: "See my answers", liveEndedEarly: "The teacher ended this quiz early.",
    liveBack: "Back to lessons", liveNow: (u) => `Live quiz now: ${u}`, liveLeft: "That quiz has ended. Join again with the code on the board.",
    weeksRow: (who, n) => `${who}: ${n} ${n === 1 ? "week" : "weeks"} in a row`, weekDone: "This week counts already. Well done!", weekKeep: "Practise this week to keep it going.",
    classStart: "Practise together this week to start a class streak.", you: "You", youStart: "Do a quiz or an exercise this week to start your streak.",
    yourBadges: "Your badges", badgeMaster: (u) => `Master: ${u}`, badgeReader: (u) => `Read all: ${u}`, badgeSolver: (n) => `${n} exercises right`,
    staff: "Staff",
    contests: "Contests", contestOpen: "Open", contestResults: "See results", contestRunning: "On now", contestEnded: "Ended",
    contestStartsIn: (x) => `Starts in ${x}`, contestEndsIn: (x) => `Ends in ${x}`, contestStartsAt: (d) => `Starts ${d}`,
    contestExam: "Exam", contestExamNote: "Exam mode: the book, the assistant and quizzes are closed until it ends.",
    contestWait: "The problems appear here when it starts. Stay on this page.", contestProblems: (n, m) => `${n} problems · ${m} minutes`,
    contestAnswered: (a, n) => `${a} of ${n} answered`,
    contestSaved: "Saved", contestYourPlace: (r, n) => `Your place: ${r} of ${n}`,
    contestRightOf: (c, n) => `${c} of ${n} right`, contestNotTaken: "You did not take part", contestBoard: "Leaderboard",
    contestRightAns: "Right answer", contestYourAns: "Your answer", contestNoAns: "Not answered",
    contestExamOn: "An exam is running. Only the contest is open until it ends.", contestSignIn: "Sign in with your student ID to take part.",
    contestMinutes: (m) => `${m} min`, contestRight: "Right!", contestWrong: "Not right",
    peerTitle: (n) => `Your 1-to-5 group (group ${n})`, peerYouLead: "You lead this group. Help your classmates with the units below.",
    peerLeader: (name) => `Your leader: ${name}`, peerHelpWith: "Help with:",
    // Questions for the teacher (en)
    tqAsk: "Ask your teacher", tqStuck: "Is something in this lesson not clear?", tqTitle: "Questions for your teacher",
    tqReadFirst: "Your teacher already answered these. Read them first:", tqLabel: "Write your question",
    tqPrivacy: "Your teacher sees your name. Your classmates do not.", tqSend: "Send", tqCancel: "Cancel",
    tqSent: "Your question was sent. The answer will be on your home page.", tqClose: "Close", tqLeft: (n) => `${n} letters left`,
    tqWaiting: "Waiting", tqAnswered: "Answered", tqDelete: "Delete", tqDeleteSure: "Delete this question?",
    tqMine: "My questions", tqClass: "From your class", tqTeacher: "Your teacher:", tqOnlyYou: "Only you see this answer",
    // Daily problem and class league (en)
    dpTitle: "Problem of the day", dpOnce: "You have one answer. Think first, then tap.", dpDays: (n) => `${n} ${n === 1 ? "day" : "days"} in a row`,
    dpRight: "Right!", dpWrong: "Not this time. Well done for trying!", dpPoints: (n) => `+${n} ${n === 1 ? "point" : "points"} for your class`,
    dpTomorrow: "A new problem comes tomorrow.", dpChanged: "The problem changed while your page was open. Here is today's problem.",
    dpLeague: "Class league", dpWeek: "This week", dpTerm: "This term", dpAverage: "points per student", dpTookPart: (a, b) => `${a} of ${b} students took part`,
    placeHome: "Home", placeWork: "My work", placePractice: "Practice", placeProgress: "My progress",
    // My work (en)
    mwTodo: "To do", mwOverdue: "Overdue", mwDone: "Done",
    mwNoTodo: "Nothing to do right now. Well done!", mwNoOverdue: "Nothing is late. Well done!",
    mwNoDone: "Nothing here yet. Your quizzes, exercises, lessons and contests will be kept here.",
    mwLateOk: "The day has passed, but you can still do this work.",
    mwReading: "Reading", mwQuiz: "Quiz", mwExercises: "Exercises", mwContest: "Contest", mwMock: "Mock exam", mwLive: "Live quiz",
    mwDaily: "Problem of the day", mwQuestion: "Question to your teacher",
    mwShow: "Show", mwAll: "Everything", mwOnlyQuiz: "Quizzes", mwOnlyExercises: "Exercises", mwOnlyContest: "Contests and exams", mwOnlyLive: "Live quizzes",
    mwOnlyReading: "Lessons read", mwOnlyDaily: "Problems of the day", mwOnlyQuestion: "Questions to your teacher",
    mwFromTeacher: "From your teacher", mwOwn: "My own", mwNotTaken: "Not taken", mwHandedIn: "Handed in",
    mwToday: "Today", mwWeek: "This week", mwMore: "Show more", mwWasDue: (d) => `Was due ${d}`, mwClosed: "Your teacher has closed this unit for now",
    mwSignIn: "Sign in to see your work", mwSignInWhy: "Your work, quizzes and answers are kept for you when you sign in.",
    mwGone: "This work is not open any more.", mwScore: (r, n) => `${r} of ${n} right`,
    mwMissed: "Only the ones I missed", mwNoMissed: "You missed none. Well done!", mwQuizAgain: "Try this quiz again", mwQuizAgainNote: "You get new questions on the same unit.",
    mwNotSaved: "Your answer was not saved", mwEmpty: "You left this empty", mwYourRight: "Your answer · right",
    mwTries: (n) => `You tried ${n} times`, mwExercisesAgain: "Open these exercises again",
    mwOld: (n) => (n === 1 ? "1 more exercise from before. Its text was not saved." : `${n} more exercises from before. Their text was not saved.`),
    // (end: My work en)
    // Places (en)
    plMenu: "Main menu", plTodo: "To do", plSeeAll: "See all", plNothing: "Nothing to do right now. Well done!", plLessons: "All units and lessons",
    plNew: "New since your last visit",
    plMarks: (s) => `Your ${s} marks are ready`, plMarksN: (n) => `Your marks are ready in ${n} subjects`,
    plAnswer: () => "Your teacher answered your question", plAnswerN: (n) => `Your teacher answered ${n} of your questions`,
    plResults: (x) => `Results are ready: ${x}`, plResultsN: (n) => `The results of ${n} contests are ready`,
    plWork: (x) => `New work: ${x}`, plWorkN: (n) => `${n} new pieces of work from your teacher`,
    plContest: (x) => `New contest: ${x}`, plContestN: (n) => `${n} new contests`,
    plBadge: () => "You earned a new badge!", plBadgeN: (n) => `You earned ${n} new badges!`,
    plStrongIn: (a, b) => `You are strong in ${a} of ${b} units`, plSee: "See your marks, days at school and topics",
    plSignIn: "Sign in with your student ID to see your progress.",
    plMyMarks: "My marks", plTerm: (n) => `Semester ${n}`, plNoMarks: "There are no marks to show yet.", plWaiting: "Your teacher has not finished these marks yet",
    plNoMark: "No mark", plOutOf: "out of 100",
    plDays: "My days at school", plPresent: "Present", plLate: "Late", plAbsent: "Absent", plNoDays: "Your teacher has not taken the register yet.",
    plNeverAbsent: "You have not missed a single day. Well done!", plMissed: "Days you were absent", plExcused: "with permission",
    plTopics: "My topics", plStrong: "Strong", plStrongHint: "You know these well.", plGrowing: "Growing", plGrowingHint: "You are on the way. Keep practising.",
    plStart: "Start here", plStartHint: "Good units to work on next.",
    // (end: Places en)
    // Contest finish (en)
    contestMock: "Mock exam", contestFinish: "Finish", contestFinishNow: "Finish now", contestGoBack: "Go back",
    contestTimeLeft: "Time left", contestToNumbers: "Go to the problem numbers", contestLegendDone: "Answered", contestFlag: "Look at this again",
    contestChange: "Tap a number to go to that problem. You can change an answer until you finish or the time is up.",
    contestSaving: "Saving…", contestNotSaved: "Not saved. Trying again…", contestNoServer: "The school computer cannot be reached. Trying again…",
    contestPressAgain: "The school computer cannot be reached. Press again in a moment.",
    contestLost: (list) => `The time was up before these answers could be saved: ${list}. Tell your teacher.`,
    contestContinue: "Your teacher lets you continue.",
    contestEndNote: "This is the last problem. Check the ones you left out, then finish.",
    contestFinishTitle: "Do you want to finish?", contestYouAnswered: (a, n) => `You answered ${a} of ${n}.`, contestAllAnswered: (n) => `You answered all ${n}.`,
    contestBlank: "Not answered:", contestFlagged: "To look at again:", contestNoUndo: "After you finish, you cannot change your answers.",
    contestWaitSaving: "Some answers are not saved yet. Wait a moment…",
    contestHandedIn: "You have handed in", contestResultsAt: (time) => `Results come at ${time}, when the time is up for everyone.`,
    contestOthersWork: "Others are still working. The book, the assistant and quizzes stay closed until then.",
    contestSignOutNote: "Sign out so another student can use this computer. Sign in later to see your result.", contestHome: "Back to the home page",
    contestNotTakenNote: "Here are the problems, to practise.", contestAllProblems: "All problems", contestMissed: (n) => `Only the ones I missed (${n})`,
    contestAllRight: "You got every problem right.", contestTryAgain: "Try it again", contestPractice: "Practice",
    contestPracticeNote: "Practice: this does not change your result.",
    // (end: Contest finish en)
    rdTitle: "Grade 8 exam", rdDays: (n) => `${n} days to the Grade 8 exam`, rdTomorrow: "The exam is tomorrow", rdToday: "The exam is today",
    rdReady: "Ready", rdAlmost: "Almost", rdNotYet: "Not yet", rdTooLittle: "Practise more",
    rdTooLittleNote: "Practise more units so we can tell how ready you are.", rdScore: "Readiness",
    rdUnits: (a, b) => `${a} of ${b} units practised`, rdMock: (r, n) => `Last mock exam: ${r}/${n}`,
    rdWorkOn: "Work on these units", rdNote: "This is an estimate from your practice, not the official result.",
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
    joinGroup: "የማጠናከሪያ ቡድን ይቀላቀሉ", groupCodeHint: "አስጠኚዎ የሰጡዎትን ኮድ ይጻፉ።", groupCode: "የቡድን ኮድ", find: "ፈልግ",
    withTutor: (name) => `ከ${name} ጋር`, join: "ተቀላቀል",
    username: "የተጠቃሚ ስም", password: "የይለፍ ቃል", signIn: "ይግቡ", signOut: "ይውጡ", skipSignIn: "ሳይገቡ ይጠቀሙ",
    signInHint: "በካርድዎ ላይ ያለውን የተማሪ መለያ ቁጥርና የይለፍ ቃል ይጻፉ። መምህራን፦ የተጠቃሚ ስምዎን።", idOrUsername: "የተማሪ መለያ ወይም የተጠቃሚ ስም",
    forgotPassword: "የይለፍ ቃልዎን ረሱት? መምህርዎን አዲስ ካርድ ይጠይቁ።", studentId: "የተማሪ መለያ",
    choosePassword: "የራስዎን የይለፍ ቃል ይምረጡ", choosePasswordHint: "ቢያንስ 6 ፊደላት፣ የተማሪ መለያዎ ያልሆነ። እርስዎ ብቻ ሊያውቁት ይገባል።",
    currentPassword: "በካርድዎ ላይ ያለው የይለፍ ቃል", newPassword: "አዲስ የይለፍ ቃል", repeatPassword: "አዲሱን የይለፍ ቃል እንደገና",
    passwordsDiffer: "ሁለቱ የይለፍ ቃሎች አንድ አይደሉም።", savePassword: "የይለፍ ቃል አስቀምጥ", changePassword: "የይለፍ ቃል ቀይር",
    whereYouLearn: "የሚማሩበት", groupLabel: "የማጠናከሪያ ቡድን",
    signInAgain: "እባክዎ እንደገና ይግቡ።", classGone: "ክፍልዎ በዚህ ዓመት ዝርዝር ውስጥ የለም። እንደገና ይምረጡ።",
    yourWork: "ከመምህርዎ የተሰጠ ሥራ", workRead: "ንባብ", workQuiz: "ፈተና", workExercises: "መልመጃ", triedOf: (i, n) => `ከ${n} ${i} ተሞክሯል`, openLesson: "ትምህርቱን ክፈት", allTried: "ሁሉንም ሞክረዋል። ጎበዝ!", due: (d) => `እስከ ${d}`, done: "ተሠርቷል",
    srTitle: "ብልህ ክለሳ", srHint: (n) => `ከዚህ በፊት የተሳሳቱባቸው ${n} ጥያቄዎች። ዛሬ እንደገና ይሞክሩ።`, srGo: "ጀምር", srNone: "ዛሬ የሚከለስ የለም። ጎበዝ!",
    srLater: (n) => `ሌሎች ${n} ከጥቂት ቀናት በኋላ ይመለሳሉ።`, srLearned: (n) => `${n} በሚገባ ተምረዋል።`, srHow: "የተሳሳቱት ጥያቄ ከ1፣ ከ3 እና ከ7 ቀናት በኋላ ይመለሳል። በእያንዳንዱ ጊዜ በትክክል ከመለሱ ተምረውታል ማለት ነው።",
    srNext: "ቀጣይ", srLast: "ጨርስ", srDone: "ክለሳው ተጠናቀቀ", srScore: (r, n) => `ከ${n} ${r} ትክክል`, srNowLearned: "ተምረውታል! ከእንግዲህ አይመለስም።", srSoon: "ከጥቂት ቀናት በኋላ ይመለሳል።", srSkip: "እለፍ",
    srSignIn: "የተሳሳቱባቸውን ጥያቄዎች ለመከለስ ይግቡ።", srMore: (n) => `ሌሎች ${n} እየጠበቁ ነው። ሌላ ዙር ይቀጥሉ?`, srAgain: "ሌላ ዙር",
    tnTitle: "የመምህርዎ ማስታወሻዎች", plNote: () => "መምህርዎ ማስታወሻ ጽፈውልዎታል", plNoteN: (n) => `ከመምህርዎ ${n} አዲስ ማስታወሻዎች`,
    keys: "የሒሳብ ቁልፎች", keySquare: "ካሬ", keyCube: "ኩብ", keyRoot: "ካሬ ዘር", keyCubeRoot: "ኩብ ዘር", keyFraction: "ክፍልፋይ", keyTimes: "ሲባዛ", keyDivide: "ሲካፈል", keyMinus: "ሲቀነስ", keyPower: "አርቢ", keyPi: "ፓይ", keyIn: "የስብስቡ አባል ነው", keyNotIn: "የስብስቡ አባል አይደለም", keySubset: "ንዑስ ስብስብ ነው", keyUnion: "ኅብረት", keyMeet: "ጋራ", keyEmpty: "ባዶ ስብስብ", keyBraces: "የስብስብ ቅንፍ", keyBrackets: "ቅንፍ", keyLessEqual: "ያነሰ ወይም እኩል", keyMoreEqual: "የበለጠ ወይም እኩል", keyDegree: "ዲግሪ",
    againTitle: "እንደገና ይሞክሩ", againHint: (n) => `የተሳሳቱባቸው ${n} መልመጃዎች። በትክክል ሲመልሱ ይጠፋሉ።`, againUnit: (n) => `${n} እንደገና የሚሞከሩ`, againGo: "ተለማመድ", againDone: "ሁሉም ተጠናቀቀ። ጎበዝ!", againNone: "በዚህ ምዕራፍ እንደገና የሚሞከር የለም።",
    liveJoin: "የቀጥታ ውድድሩን ይቀላቀሉ", liveHint: "መምህርዎ ኮዱን በሰሌዳው ላይ ያሳያሉ።", liveCode: "በሰሌዳው ላይ ያለው ኮድ", liveName: "ስምዎ",
    liveJoinBtn: "ተቀላቀል", liveIn: (n) => `ገብተዋል፣ ${n}!`, liveWait: "ሰሌዳውን ይመልከቱ። ውድድሩ በቅርቡ ይጀምራል።", liveQ: (i, n) => `ጥያቄ ${i} ከ${n}`,
    liveSent: "መልስዎ ተልኳል። ሌሎችን ይጠብቁ።", liveRight: "ትክክል!", liveWrong: "በዚህ ጊዜ አልሆነም", liveNone: "ጊዜው አልቋል",
    livePlace: (r, n) => `ከ${n} ${r}ኛ`, livePoints: (p) => `${p} ነጥብ`, liveOver: "ውድድሩ አልቋል!", liveRightCount: (c, n) => `ከ${n} ${c} ትክክል`,
    liveSeeAnswers: "መልሶቼን ይመልከቱ", liveEndedEarly: "መምህሩ ውድድሩን ቀደም ብለው አቁመውታል።",
    liveBack: "ወደ ትምህርቶች ተመለስ", liveNow: (u) => `የቀጥታ ውድድር አሁን፦ ${u}`, liveLeft: "ያ ውድድር አልቋል። በሰሌዳው ላይ ባለው ኮድ እንደገና ይቀላቀሉ።",
    weeksRow: (who, n) => `${who}፦ ${n} ${n === 1 ? "ሳምንት" : "ሳምንታት"} በተከታታይ`, weekDone: "ይህ ሳምንት ተቆጥሯል። ጎበዝ!", weekKeep: "እንዲቀጥል በዚህ ሳምንት ይለማመዱ።",
    classStart: "የክፍል ተከታታይነት ለመጀመር በዚህ ሳምንት አብረው ይለማመዱ።", you: "እርስዎ", youStart: "ተከታታይነትዎን ለመጀመር በዚህ ሳምንት ፈተና ወይም መልመጃ ይሥሩ።",
    yourBadges: "ባጆችዎ", badgeMaster: (u) => `ባለሙያ፦ ${u}`, badgeReader: (u) => `ሙሉ ንባብ፦ ${u}`, badgeSolver: (n) => `${n} መልመጃዎች በትክክል`,
    staff: "ሠራተኞች",
    contests: "ውድድሮች", contestOpen: "ክፈት", contestResults: "ውጤቱን እይ", contestRunning: "አሁን በሂደት ላይ", contestEnded: "ተጠናቋል",
    contestStartsIn: (x) => `በ${x} ይጀምራል`, contestEndsIn: (x) => `በ${x} ያልቃል`, contestStartsAt: (d) => `${d} ይጀምራል`,
    contestExam: "ፈተና", contestExamNote: "የፈተና ሁኔታ፦ እስኪያልቅ መጽሐፉ፣ ረዳቱና ፈተናዎች ዝግ ናቸው።",
    contestWait: "ሲጀምር ጥያቄዎቹ እዚህ ይታያሉ። በዚህ ገጽ ላይ ይቆዩ።", contestProblems: (n, m) => `${n} ጥያቄዎች · ${m} ደቂቃ`,
    contestAnswered: (a, n) => `ከ${n} ጥያቄ ${a} ተመልሷል`,
    contestSaved: "ተቀምጧል", contestYourPlace: (r, n) => `ደረጃዎ፦ ከ${n} ${r}ኛ`,
    contestRightOf: (c, n) => `ከ${n} ጥያቄ ${c} ትክክል`, contestNotTaken: "አልተሳተፉም", contestBoard: "የደረጃ ሰንጠረዥ",
    contestRightAns: "ትክክለኛ መልስ", contestYourAns: "የእርስዎ መልስ", contestNoAns: "አልተመለሰም",
    contestExamOn: "ፈተና በሂደት ላይ ነው። እስኪያልቅ ውድድሩ ብቻ ክፍት ነው።", contestSignIn: "ለመሳተፍ በተማሪ መታወቂያዎ ይግቡ።",
    contestMinutes: (m) => `${m} ደቂቃ`, contestRight: "ትክክል!", contestWrong: "ትክክል አይደለም",
    peerTitle: (n) => `የእርስዎ 1 ለ 5 ቡድን (ቡድን ${n})`, peerYouLead: "እርስዎ የዚህ ቡድን መሪ ነዎት። የክፍል ጓደኞችዎን ከታች ባሉት ምዕራፎች ይርዷቸው።",
    peerLeader: (name) => `መሪዎ፦ ${name}`, peerHelpWith: "እርዳታ በ፦",
    // Questions for the teacher (am)
    tqAsk: "መምህርዎን ይጠይቁ", tqStuck: "በዚህ ትምህርት ውስጥ ግልጽ ያልሆነ ነገር አለ?", tqTitle: "ለመምህርዎ የቀረቡ ጥያቄዎች",
    tqReadFirst: "ለእነዚህ ጥያቄዎች መምህርዎ መልስ ሰጥተዋል። መጀመሪያ ያንብቧቸው፦", tqLabel: "ጥያቄዎን ይጻፉ",
    tqPrivacy: "መምህርዎ ስምዎን ያያሉ። የክፍል ጓደኞችዎ ግን አያዩትም።", tqSend: "ላክ", tqCancel: "ተመለስ",
    tqSent: "ጥያቄዎ ተልኳል። መልሱን በመነሻ ገጽዎ ላይ ያገኙታል።", tqClose: "ዝጋ", tqLeft: (n) => `${n} ፊደላት ቀርተዋል`,
    tqWaiting: "መልስ በመጠበቅ ላይ", tqAnswered: "ተመልሷል", tqDelete: "ሰርዝ", tqDeleteSure: "ይህ ጥያቄ ይሰረዝ?",
    tqMine: "የእኔ ጥያቄዎች", tqClass: "ከክፍልዎ", tqTeacher: "መምህርዎ፦", tqOnlyYou: "ይህን መልስ የሚያዩት እርስዎ ብቻ ነዎት",
    // Daily problem and class league (am)
    dpTitle: "የዕለቱ ጥያቄ", dpOnce: "አንድ ጊዜ ብቻ ነው የሚመልሱት። መጀመሪያ ያስቡ፣ ከዚያ ይንኩ።", dpDays: (n) => `${n} ተከታታይ ${n === 1 ? "ቀን" : "ቀናት"}`,
    dpRight: "ትክክል!", dpWrong: "ለዛሬ አልተሳካም። ስለሞከሩ ጎበዝ!", dpPoints: (n) => `ለክፍልዎ +${n} ነጥብ`,
    dpTomorrow: "አዲስ ጥያቄ ነገ ይመጣል።", dpChanged: "ገጽዎ ክፍት እያለ ጥያቄው ተቀይሯል። የዛሬው ጥያቄ ይኸውና።",
    dpLeague: "የክፍሎች ሊግ", dpWeek: "በዚህ ሳምንት", dpTerm: "በዚህ ወሰነ ትምህርት", dpAverage: "ነጥብ በተማሪ", dpTookPart: (a, b) => `ከ${b} ተማሪዎች ${a} ተሳትፈዋል`,
    placeHome: "መነሻ", placeWork: "ሥራዬ", placePractice: "ልምምድ", placeProgress: "እድገቴ",
    // My work (am)
    mwTodo: "የሚሠራ", mwOverdue: "ቀኑ ያለፈ", mwDone: "የተሠራ",
    mwNoTodo: "አሁን የሚሠራ ነገር የለም። ጎበዝ!", mwNoOverdue: "ቀኑ ያለፈ ሥራ የለም። ጎበዝ!",
    mwNoDone: "እስካሁን ምንም የለም። ፈተናዎችዎ፣ መልመጃዎችዎ፣ ያነበቧቸው ትምህርቶችና ውድድሮች እዚህ ይቀመጣሉ።",
    mwLateOk: "ቀኑ አልፏል፤ ነገር ግን አሁንም መሥራት ይችላሉ።",
    mwReading: "ንባብ", mwQuiz: "ፈተና", mwExercises: "መልመጃ", mwContest: "ውድድር", mwMock: "የሙከራ ፈተና", mwLive: "የቀጥታ ውድድር",
    mwDaily: "የዕለቱ ጥያቄ", mwQuestion: "ለመምህርዎ የቀረበ ጥያቄ",
    mwShow: "አሳይ", mwAll: "ሁሉንም", mwOnlyQuiz: "ፈተናዎች", mwOnlyExercises: "መልመጃዎች", mwOnlyContest: "ውድድሮችና የሙከራ ፈተናዎች", mwOnlyLive: "የቀጥታ ውድድሮች",
    mwOnlyReading: "የተነበቡ ትምህርቶች", mwOnlyDaily: "የዕለቱ ጥያቄዎች", mwOnlyQuestion: "ለመምህርዎ የቀረቡ ጥያቄዎች",
    mwFromTeacher: "ከመምህርዎ", mwOwn: "የራሴ", mwNotTaken: "አልተወሰደም", mwHandedIn: "ገቢ ተደርጓል",
    mwToday: "ዛሬ", mwWeek: "በዚህ ሳምንት", mwMore: "ተጨማሪ አሳይ", mwWasDue: (d) => `እስከ ${d} ነበር`, mwClosed: "ይህን ምዕራፍ መምህርዎ ለጊዜው ዘግተውታል",
    mwSignIn: "ሥራዎን ለማየት ይግቡ", mwSignInWhy: "ሲገቡ ሥራዎ፣ ፈተናዎችዎና መልሶችዎ ይቀመጡልዎታል።",
    mwGone: "ይህ ሥራ አሁን ክፍት አይደለም።", mwScore: (r, n) => `ከ${n} ${r} ትክክል`,
    mwMissed: "የተሳሳትኳቸውን ብቻ", mwNoMissed: "ምንም አልተሳሳቱም። ጎበዝ!", mwQuizAgain: "ይህን ፈተና እንደገና ይሞክሩ", mwQuizAgainNote: "በዚሁ ምዕራፍ ላይ አዲስ ጥያቄዎች ያገኛሉ።",
    mwNotSaved: "መልስዎ አልተቀመጠም", mwEmpty: "ሳይመልሱ አልፈውታል", mwYourRight: "የእርስዎ መልስ · ትክክል",
    mwTries: (n) => `${n} ጊዜ ሞክረዋል`, mwExercisesAgain: "እነዚህን መልመጃዎች እንደገና ክፈት",
    mwOld: (n) => `ከዚህ በፊት የተሠሩ ሌሎች ${n} መልመጃዎች አሉ። ጽሑፋቸው አልተቀመጠም።`,
    // (end: My work am)
    // Places (am)
    plMenu: "ዋና ማውጫ", plTodo: "የሚሠሩ ሥራዎች", plSeeAll: "ሁሉንም አሳይ", plNothing: "አሁን የሚሠራ ሥራ የለም። ጎበዝ!", plLessons: "ሁሉም ምዕራፎችና ትምህርቶች",
    plNew: "ከመጨረሻ ጉብኝትዎ ወዲህ አዲስ ነገር",
    plMarks: (s) => `የ${s} ውጤትዎ ወጥቷል`, plMarksN: (n) => `የ${n} ትምህርቶች ውጤትዎ ወጥቷል`,
    plAnswer: () => "መምህርዎ ለጥያቄዎ መልስ ሰጥተዋል", plAnswerN: (n) => `መምህርዎ ለ${n} ጥያቄዎችዎ መልስ ሰጥተዋል`,
    plResults: (x) => `ውጤቱ ታውቋል፦ ${x}`, plResultsN: (n) => `የ${n} ውድድሮች ውጤት ታውቋል`,
    plWork: (x) => `አዲስ ሥራ፦ ${x}`, plWorkN: (n) => `ከመምህርዎ ${n} አዳዲስ ሥራዎች`,
    plContest: (x) => `አዲስ ውድድር፦ ${x}`, plContestN: (n) => `${n} አዳዲስ ውድድሮች`,
    plBadge: () => "አዲስ ባጅ አግኝተዋል!", plBadgeN: (n) => `${n} አዳዲስ ባጆች አግኝተዋል!`,
    plStrongIn: (a, b) => `ከ${b} ምዕራፎች በ${a} ጠንካራ ነዎት`, plSee: "ውጤትዎን፣ ትምህርት ቤት የተገኙባቸውን ቀናትና ርዕሶችዎን ይመልከቱ",
    plSignIn: "እድገትዎን ለማየት በተማሪ መለያ ቁጥርዎ ይግቡ።",
    plMyMarks: "ውጤቶቼ", plTerm: (n) => `${n}ኛ ወሰነ ትምህርት`, plNoMarks: "እስካሁን የሚታይ ውጤት የለም።", plWaiting: "መምህርዎ ይህን ውጤት ገና አልጨረሱም",
    plNoMark: "ውጤት የለም", plOutOf: "ከ100",
    plDays: "ትምህርት ቤት የተገኘሁባቸው ቀናት", plPresent: "የተገኙበት", plLate: "ያረፈዱበት", plAbsent: "የቀሩበት", plNoDays: "መምህርዎ የመገኘት መዝገብ ገና አልመዘገቡም።",
    plNeverAbsent: "አንድም ቀን አልቀሩም። ጎበዝ!", plMissed: "የቀሩባቸው ቀናት", plExcused: "በፈቃድ",
    plTopics: "ርዕሶቼ", plStrong: "ጠንካራ", plStrongHint: "እነዚህን በደንብ ያውቃሉ።", plGrowing: "በማደግ ላይ", plGrowingHint: "ጥሩ እየሄዱ ነው። ልምምድዎን ይቀጥሉ።",
    plStart: "ከዚህ ይጀምሩ", plStartHint: "ቀጥሎ ለመሥራት ጥሩ ምዕራፎች።",
    // (end: Places am)
    // Contest finish (am)
    contestMock: "የሙከራ ፈተና", contestFinish: "ጨርስ", contestFinishNow: "አሁን ጨርስ", contestGoBack: "ተመለስ",
    contestTimeLeft: "የቀረው ጊዜ", contestToNumbers: "ወደ ጥያቄ ቁጥሮቹ ሂድ", contestLegendDone: "የተመለሰ", contestFlag: "እንደገና ልየው",
    contestChange: "ወደ ጥያቄው ለመሄድ ቁጥሩን ይንኩ። እስኪጨርሱ ወይም ሰዓቱ እስኪያልቅ መልስዎን መቀየር ይችላሉ።",
    contestSaving: "በማስቀመጥ ላይ…", contestNotSaved: "አልተቀመጠም። እንደገና እየሞከረ ነው…", contestNoServer: "የትምህርት ቤቱን ኮምፒውተር ማግኘት አልተቻለም። እንደገና እየሞከረ ነው…",
    contestPressAgain: "የትምህርት ቤቱን ኮምፒውተር ማግኘት አልተቻለም። ከትንሽ ጊዜ በኋላ እንደገና ይጫኑ።",
    contestLost: (list) => `እነዚህ መልሶች ሳይቀመጡ ሰዓቱ አልቋል፦ ${list}። ለመምህርዎ ይንገሩ።`,
    contestContinue: "መምህርዎ እንዲቀጥሉ ፈቅደዋል።",
    contestEndNote: "ይህ የመጨረሻው ጥያቄ ነው። የዘለሏቸውን ይመልከቱ፣ ከዚያ ይጨርሱ።",
    contestFinishTitle: "መጨረስ ይፈልጋሉ?", contestYouAnswered: (a, n) => `ከ${n} ጥያቄዎች ${a} መልሰዋል።`, contestAllAnswered: (n) => `ሁሉንም ${n} ጥያቄዎች መልሰዋል።`,
    contestBlank: "ያልተመለሱ፦", contestFlagged: "እንደገና የሚታዩ፦", contestNoUndo: "ከጨረሱ በኋላ መልስዎን መቀየር አይችሉም።",
    contestWaitSaving: "አንዳንድ መልሶች ገና አልተቀመጡም። ትንሽ ይጠብቁ…",
    contestHandedIn: "አስረክበዋል", contestResultsAt: (time) => `ውጤቱ የሁሉም ሰዓት ሲያልቅ በ${time} ይታያል።`,
    contestOthersWork: "ሌሎች ገና እየሠሩ ነው። እስከዚያ መጽሐፉ፣ ረዳቱና ፈተናዎች ዝግ ናቸው።",
    contestSignOutNote: "ሌላ ተማሪ በዚህ ኮምፒውተር እንዲጠቀም ይውጡ። ውጤትዎን ለማየት በኋላ ይግቡ።", contestHome: "ወደ መነሻ ገጽ ተመለስ",
    contestNotTakenNote: "ለመለማመድ ጥያቄዎቹ እነሆ።", contestAllProblems: "ሁሉም ጥያቄዎች", contestMissed: (n) => `የሳትኳቸው ብቻ (${n})`,
    contestAllRight: "ሁሉንም ጥያቄዎች በትክክል መልሰዋል።", contestTryAgain: "እንደገና ሞክር", contestPractice: "ልምምድ",
    contestPracticeNote: "ልምምድ፦ ይህ ውጤትዎን አይቀይርም።",
    // (end: Contest finish am)
    rdTitle: "የ8ኛ ክፍል ፈተና", rdDays: (n) => `ለ8ኛ ክፍል ፈተና ${n} ቀናት ቀርተዋል`, rdTomorrow: "ፈተናው ነገ ነው", rdToday: "ፈተናው ዛሬ ነው",
    rdReady: "ዝግጁ ነዎት", rdAlmost: "ተቃርበዋል", rdNotYet: "ገና ነው", rdTooLittle: "ተጨማሪ ይለማመዱ",
    rdTooLittleNote: "ምን ያህል ዝግጁ እንደሆኑ ለማወቅ ተጨማሪ ምዕራፎችን ይለማመዱ።", rdScore: "ዝግጁነት",
    rdUnits: (a, b) => `ከ${b} ምዕራፎች ${a} ተለማምደዋል`, rdMock: (r, n) => `የመጨረሻው የሙከራ ፈተና፦ ${r}/${n}`,
    rdWorkOn: "እነዚህን ምዕራፎች ይለማመዱ", rdNote: "ይህ ከልምምድዎ የተገመተ ነው እንጂ ይፋዊ ውጤት አይደለም።",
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
  staffToken: sessionStorageGet("staffToken") || "",
  library: [], grade: null,
  view: "home", tab: "lessons", unitId: null,
  section: null,                       // the lesson being read
  summary: null, summaryBusy: false,
  quiz: null, quizAnswers: [], quizIndex: 0, quizResult: null, quizBusy: false,
  quizWork: null,                      // the teacher's quiz work that was opened (its id)
  health: null,
  // Who is learning: the class chosen on this computer, and (in PIN mode) the signed-in student.
  classes: [], studentMode: "anonymous",
  classId: localStorageGet("classId") || "",
  studentToken: sessionStorageGet("studentToken") || "",
  student: loadJSON("student", null),        // { name, classLabel } for the top bar
  work: [],                                  // assignments for the class, newest due first
  contests: [], exam: null, clockOffset: 0,  // the class's contests; a running exam closes the rest of the page
};
// Reading progress and best quiz scores are kept on this device, for each student apart (lab
// computers are shared); for a signed-in student the server keeps them too, so the teacher
// sees who did the work. read: 1 = done, 2 = done but the server does not know yet.
const progressKey = () => (state.studentToken && state.student?.login_id ? `progress:${state.student.login_id}` : "progress");
const loadProgress = () => loadJSON(progressKey(), { read: {}, best: {}, last: null });
let progressOf = progressKey();
let progress = loadProgress();
const saveProgress = () => localStorageSet(progressOf, JSON.stringify(progress));

/** Someone else uses the page now: their own progress, and nothing of the last one's answers. */
function changeLearner() {
  if (progressOf === progressKey()) return;
  progressOf = progressKey();
  progress = loadProgress();
  answers.clear();
  Object.assign(state, { unitId: null, section: null, chat: [], quiz: null, quizResult: null, quizWork: null });
}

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
  home: '<path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z"/>',
  chart: '<path d="M4 20V10M12 20V4M20 20v-7"/>',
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
  flame: '<path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.07-2.14-.22-4.05 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.15.43-2.29 1-3a2.5 2.5 0 0 0 2.5 2.5z"/>',
  flag: '<path d="M4 22V4a1 1 0 0 1 1-1h13l-3 5 3 5H4"/>',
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
  const asStaff = path.startsWith("/api/teacher/") || path.includes("refresh=true");
  if (asStaff && state.staffToken) headers.Authorization = `Bearer ${state.staffToken}`;
  if (asStaff && state.pin) headers["X-Teacher-Pin"] = state.pin;
  const asPlayer = /^\/api\/live\/\d/.test(path);   // a live quiz player: the player key is enough
  if (asStaff || asPlayer) { /* not the student's own request */ }
  else if (state.studentToken) headers["X-Student-Token"] = state.studentToken;
  else if (state.classId) headers["X-Class-Id"] = state.classId;
  const res = await fetch(path, { ...options, headers });
  if (!res.ok) {
    let detail = res.statusText;
    let details = {};
    try { const body = await res.json(); detail = body.error?.message || body.detail || detail; details = body.error?.details || {}; } catch { /* not JSON */ }
    const err = new Error(detail);
    err.status = res.status;
    if (res.status === 409 && details.exam) {          // an exam has started: only the contest is open
      state.exam = details.exam;
      setTimeout(() => go(`#contest/${details.exam}`), 0);
    }
    if (res.status === 401 && asStaff) setStaffToken("");
    if (res.status === 401 && headers["X-Student-Token"]) {
      // The student's session ended (new card printed, or 6 hours passed).
      setStudent(null);
      setTimeout(() => go("#signin"), 0);
    }
    if (res.status === 403 && headers["X-Student-Token"] && state.mustChange) setTimeout(() => go("#password"), 0);
    throw err;
  }
  return res;
}

/** The same session as /admin, so staff signed in there need not sign in again in this tab. */
function setStaffToken(token) {
  state.staffToken = token;
  sessionStorageSet("staffToken", token);
}

function errorText(err) {
  if (err.status === 503) return t("modelDown");
  // The server's own words are clear for sign-in and permission answers; other failures get the general note.
  return [400, 401, 403, 404, 409, 422].includes(err.status) ? err.message : `${t("error")} ${err.message}`;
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
  redrawPlace();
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
    if (["work", "mywork", "review"].includes(state.view)) route();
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
    go(unitHash(state.unitId, b.dataset.tab, { lessons: state.section?.id, quiz: state.quizWork }[b.dataset.tab]))),
);

// ------------------------------------------------------------------- routing
const TABS = ["lessons", "summary", "ask", "quiz"];

function showView(name) {
  state.view = name;
  renderPlaces();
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
  if (state.exam && !["contest", "signin", "password", "teacher"].includes(parts[0])) {
    go(`#contest/${state.exam}`);                 // while an exam runs, the contest is the whole page
    return;
  }
  if (parts[0] === "contest" && parts[1]) {
    openContest(parts[1]);
    return;
  }
  if (parts[0] === "mywork") { openMyWork(parts[1] || "todo"); return; }
  if (parts[0] === "review" && parts[2]) { openReview(parts[1], parts[2]); return; }
  if (parts[0] === "smartreview") { openSmartReview(); return; }
  if (parts[0] === "practice") { openPractice(); return; }
  if (parts[0] === "progress") { openMyProgress(); return; }
  if (parts[0] === "live") {
    openLive(parts[1] || "");
    return;
  }
  if (parts[0] === "class") {
    showView("class");
    renderClassPicker(parts[1] || null);
    return;
  }
  if (parts[0] === "group") {
    showView("class");
    renderJoinGroup(parts[1] || "");
    return;
  }
  if (parts[0] === "signin") {
    showView("class");
    renderSignIn();
    return;
  }
  if (parts[0] === "password") {
    showView("class");
    renderPasswordChange();
    return;
  }
  if (parts[0] === "work" && parts[1]) { openWork(parts[1]); return; }
  if (parts[0] === "again" && unitById(parts[1])) {
    if (state.unitId !== parts[1]) setUnit(parts[1]);
    showView("work");
    renderAgain(parts[1]);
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
    if (state.tab === "quiz" && parts[3]) chooseQuizWork(parts[3]);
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
  state.quiz = null; state.quizResult = null; state.quizBusy = false; state.quizWork = null;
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
  redrawPlace();
  if (currentUnit()) {
    renderUnitHero();
    renderLessons();
    if (!state.summaryBusy) renderSummary();
    renderAskEmpty(false);
    if (!state.quizBusy) renderQuiz();
  }
  if (state.view === "teacher") loadTeacher();
  if (state.view === "class") route();
  if (state.view === "contest" && contest.data) renderContest();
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
    const classGrade = Number(currentClass()?.grade);
    const own = state.library.some((g) => g.grade === classGrade) ? classGrade : null;
    state.grade = own ?? unitById(progress.last?.unitId)?.grade ?? state.library[0]?.grade ?? null;
  }
}

/** Home. A signed-in student's own page is in student/places.js; for anyone else, the units are here. */
function renderHome() {
  if (state.view !== "home") return;             // drawn when it is opened
  fill($("#home"), state.studentToken ? studentHome() : [
    renderLiveEntry(),
    renderContestsCard(),
    renderWork(),
    keep("awards", renderAwards),
    renderContinue(),
    renderUnits(),
  ]);
}

/** The lesson read last, or null. */
function renderContinue() {
  const unit = unitById(progress.last?.unitId);
  const section = unit?.sections.find((s) => s.id === progress.last.sectionId);
  return section ? continueCard(t("continueLabel"), unit, section) : null;
}

function continueCard(label, unit, section) {
  return el("button", { class: "continue accent", style: `--h:${unitHue(unit)}`, onclick: () => go(unitHash(unit.id, "lessons", section.id)) },
    el("span", { class: "glyph" }, unitGlyph(unit)),
    el("span", { class: "grow" }, el("small", {}, label), el("strong", {}, secLabel(section)),
      el("span", { class: "muted" }, `${t("grade")} ${unit.grade} · ${t("unit")} ${unit.number}: ${unit.title}`)),
    el("span", { class: "go" }, icon("right")));
}

/** Every unit of a grade: on Practice, and on Home for those who are not signed in. */
function renderUnits() {
  const grade = state.library.find((g) => g.grade === state.grade) || state.library[0];
  if (!grade) return el("p", { class: "muted" }, t("noUnits"));
  return [
    el("div", { class: "section-head" },
      el("h2", {}, t("yourUnits")),
      state.library.length > 1
        ? el("div", { class: "pills" }, state.library.map((g) =>
            el("button", { class: g.grade === grade.grade ? "active" : "", onclick: () => { state.grade = g.grade; redrawPlace(); } },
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
  ];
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
    el("a", { class: "back-link", href: "#practice" }, icon("left"), t("allUnits")),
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
  if (progress.read[sectionId] === 1) return;
  progress.read[sectionId] = state.studentToken ? 2 : 1;
  saveProgress();
  renderUnitHero();
  if (state.studentToken) sendRead(sectionId).then(loadWork).then(() => { if (state.view === "home") renderHome(); });
}

/** Tell the server about a finished lesson; without an answer it is sent again when the work is next loaded. */
async function sendRead(sectionId) {
  const who = progressOf;
  try {
    await api(`/api/student/sections/${encodeURIComponent(sectionId)}/done`, { method: "POST" });
    if (who === progressOf) { progress.read[sectionId] = 1; saveProgress(); }
  } catch { /* kept on this device */ }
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
  const unit = (q.unitId && unitById(q.unitId)) || currentUnit();
  const id = `${q.sectionId || state.section?.id}|${q.label}|${q.context.slice(0, 30)}|${q.text.slice(0, 80)}`;
  if (q.fresh) answers.delete(id);
  const st = answers.get(id) || { choice: null, text: "", result: null, revealed: false, busy: false, error: "" };
  answers.set(id, st);
  const box = el("div", { class: "qbox" });
  const options = checkOptions(q);
  const sectionId = q.sectionId || state.section?.id || null;
  const shown = q.type === "tf" ? [t("trueL"), t("falseL")] : q.options;

  const check = async () => {
    st.busy = true; st.error = ""; draw();
    try {
      const body = { unit_id: unit.id, question: q.text, context: q.context.slice(0, 600), section_id: sectionId, language: state.lang };
      if (["choice", "tf", "open"].includes(q.type)) Object.assign(body, { type: q.type, label: (q.label || "").slice(0, 20), page: q.page ?? null });
      if (options.length) Object.assign(body, { options, choice: st.choice }); else body.answer = st.text;
      st.result = await (await api("/api/check", { method: "POST", body: JSON.stringify(body) })).json();
    } catch (err) {
      st.error = errorText(err);
    }
    st.busy = false; draw();
    if (st.result && !st.error) q.onChecked?.(st.result);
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

    const field = options.length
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
    const input = options.length || locked ? field : el("div", { class: "q-type" }, field, mathKeys(field, `${q.context} ${q.text}`));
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
    state.studentToken ? el("div", { class: "ask-teacher-row" }, el("span", {}, t("tqStuck")), askTeacherButton("btn", unit, sec)) : null,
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
      forward),
    askTeacherButton("link ask-teacher-card", unit, sec)));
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
          if (!ev.answered) {
            answer.classList.add("not-found");
            const button = askTeacherButton("btn s", unitById(unitId), state.section, question);
            if (button) answer.append(button);
          }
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
  const best = progress.best[state.unitId], work = quizWorkNow();
  box.replaceChildren(
    el("div", { class: "card intro" },
      work ? el("span", { class: "chip accented" }, `${t("mwFromTeacher")}: ${work.title}`) : "",
      el("div", { class: "art" }, icon("quiz")),
      el("h2", {}, t("quizIntroTitle")), el("p", {}, t("quizIntroText")),
      best !== undefined ? el("span", { class: "chip good" }, t("bestQuiz")(best)) : null,
      el("button", { class: "btn primary big", onclick: startQuiz }, t("startQuiz"))),
  );
}

/** Quiz work a student tapped: the next quiz is for it, not for another one on the same unit. */
function chooseQuizWork(id) {
  if (id === state.quizWork) return;
  state.quizWork = id;
  if (state.quizBusy) return;
  state.quiz = null; state.quizResult = null;
  renderQuiz();
}

/** The teacher's work a quiz on this unit counts for: the one tapped, else the first not done yet. */
function quizWorkNow() {
  const here = state.work.filter((w) => w.kind === "quiz" && w.unit?.id === state.unitId);
  return here.find((w) => w.id === state.quizWork) || here.find((w) => !w.status?.done) || here[0] || null;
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
      const work = quizWorkNow();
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

// ------------------------------------------------------------ live class quiz
// The teacher runs the game on the board; this page shows the answer buttons.
// It asks the server once a second what is happening.
const LIVE_MARKS = ["▲", "◆", "●", "■"];
const live = { code: sessionStorageGet("liveCode") || "", token: sessionStorageGet("liveToken") || "", data: null, timer: null, shown: "", sending: false, error: "", deadline: 0 };

/** The clock and its bar, run here between the server's answers. */
function liveClock() {
  const d = live.data, timer = $("#live .lq-timer"), bar = $("#live .lq-bar i");
  if (!d || !timer || state.view !== "live") return;
  const ms = Math.max(0, live.deadline - performance.now()), seconds = Math.ceil(ms / 1000);
  timer.textContent = seconds;
  timer.classList.toggle("low", seconds <= 5);
  if (bar) bar.style.width = `${(ms / 1000 / d.seconds) * 100}%`;
}
setInterval(liveClock, 200);

function setLive(code, token) {
  live.code = code; live.token = token; live.data = null; live.shown = ""; live.error = "";
  sessionStorageSet("liveCode", code);
  sessionStorageSet("liveToken", token);
  renderPlaces();                          // no bar while playing
}

async function liveCall(path, options = {}) {
  return (await api(path, { ...options, headers: { "X-Player-Token": live.token } })).json();
}

function openLive(code) {
  showView("live");
  clearInterval(live.timer);
  if (code && code !== live.code) setLive("", "");
  if (!live.token) { renderLiveJoin(code); return; }
  live.shown = "";
  pollLive();
  live.timer = setInterval(() => {
    if (state.view !== "live") clearInterval(live.timer);
    else pollLive();
  }, 1000);
}

async function pollLive() {
  try {
    live.data = await liveCall(`/api/live/${encodeURIComponent(live.code)}`);
    renderLive();
  } catch (err) {
    if (err.status === 401) {               // the game was ended long ago, or the server restarted
      clearInterval(live.timer);
      setLive("", "");
      renderLiveJoin("", t("liveLeft"));
    }
  }
}

function renderLiveJoin(code, message = "") {
  const error = el("p", { class: "error", role: "alert" });
  const button = el("button", { class: "btn primary big", type: "submit" }, t("liveJoinBtn"));
  const codeInput = el("input", { name: "code", inputmode: "numeric", autocomplete: "off", maxlength: 7, required: true, value: code || "", "aria-label": t("liveCode") });
  const nameInput = state.studentToken ? null
    : el("input", { name: "name", maxlength: 20, minlength: 2, required: true, autocomplete: "nickname", value: localStorageGet("liveName") || "", "aria-label": t("liveName") });
  const form = el("form", { class: "card lq-join-form", onsubmit: async (e) => {
    e.preventDefault();
    error.textContent = "";
    button.disabled = true;
    try {
      const name = nameInput ? nameInput.value.trim() : "";
      const res = await (await api("/api/live/join", { method: "POST", body: JSON.stringify({ code: codeInput.value, name }) })).json();
      if (nameInput) localStorageSet("liveName", name);
      setLive(res.code, res.token);
      const target = `#live/${res.code}`;
      if (location.hash === target) openLive(res.code); else location.hash = target;
    } catch (err) {
      error.textContent = err.status === 503 ? t("modelDown") : err.message;
    } finally {
      button.disabled = false;
    }
  } },
  el("label", {}, el("span", {}, t("liveCode")), codeInput),
  nameInput ? el("label", {}, el("span", {}, t("liveName")), nameInput) : null,
  error, button);
  fill($("#live"),
    el("a", { class: "back-link", href: "#practice" }, icon("left"), el("span", {}, t("allUnits"))),
    el("div", { class: "page-head" }, el("div", {}, el("h1", {}, t("liveJoin")), el("p", { class: "muted" }, t("liveHint")))),
    message ? el("p", { class: "q-feedback" }, message) : null,
    form);
  if (!code) {
    api("/api/live/current").then((r) => r.json()).then((cur) => { if (cur.code && !codeInput.value) codeInput.value = cur.code; }).catch(() => {});
  }
  (code ? nameInput || button : codeInput).focus({ preventScroll: true });
}

async function liveAnswer(choice) {
  if (live.sending || live.data?.my_choice !== null) return;
  live.sending = true; live.error = "";
  renderLive();
  try {
    live.data = await liveCall(`/api/live/${encodeURIComponent(live.code)}/answer`, { method: "POST", body: JSON.stringify({ question: live.data.index, choice }) });
  } catch (err) {
    live.error = err.message;               // e.g. too late
  }
  live.sending = false;
  renderLive();
}

const leaveLive = (hash) => { clearInterval(live.timer); setLive("", ""); go(hash); };

function renderLive() {
  const d = live.data;
  if (!d) return;
  live.deadline = performance.now() + (d.ms_left || 0);
  const key = [d.phase, d.index, d.my_choice, live.sending, live.error, d.score, state.lang].join("|");
  if (key === live.shown) { liveClock(); return; }   // only the clock moved
  live.shown = key;
  const top = el("div", { class: "lq-top" },
    el("span", {}, `${d.name} · ${t("livePoints")(d.score)}`),
    d.index >= 0 && d.phase !== "finished" ? el("span", {}, t("liveQ")(d.index + 1, d.total)) : null);
  const options = (reveal) => el("div", { class: "lq-options" }, d.question.options.map((text, i) => {
    const mark = [el("span", { class: "lq-mark", "aria-hidden": "true" }, LIVE_MARKS[i]), el("span", {}, inline(text))];
    if (reveal) {
      return el("div", { class: `lq-option lq-opt-${i} ${i === d.question.answer_index ? "right" : "dim"}` }, mark);
    }
    const chosen = d.my_choice !== null;
    return el("button", { class: `lq-option lq-opt-${i}${chosen ? (i === d.my_choice ? " picked" : " dim") : ""}`, type: "button",
      disabled: chosen || live.sending, onclick: () => liveAnswer(i) }, mark);
  }));
  const views = {
    lobby: () => [el("div", { class: "lq-result" }, el("div", { class: "lq-big" }, t("liveIn")(d.name)), el("p", {}, t("liveWait")))],
    question: () => [
      el("div", { class: "lq-head" }, el("div", { class: "lq-question" }, inline(d.question.text)), el("div", { class: "lq-timer" }, d.seconds_left)),
      el("div", { class: "lq-bar" }, el("i", { style: `width:${(d.ms_left / 1000 / d.seconds) * 100}%` })),
      options(false),
      d.my_choice !== null ? el("p", { class: "q-feedback ok", role: "status" }, el("strong", {}, icon("check"), t("liveSent"))) : null,
      live.error ? el("p", { class: "error", role: "alert" }, live.error) : null,
    ],
    reveal: () => [
      el("div", { class: `lq-result ${d.correct ? "ok" : "no"}`, role: "status" },
        el("div", { class: "lq-big" }, d.correct ? t("liveRight") : d.my_choice === null ? t("liveNone") : t("liveWrong")),
        d.correct ? el("strong", {}, `+${d.points}`) : null,
        el("span", {}, t("livePlace")(d.rank, d.players))),
      el("div", { class: "lq-question" }, inline(d.question.text)),
      options(true),
      d.question.explanation ? el("p", { class: "lq-explain" }, inline(d.question.explanation)) : null,
    ],
    finished: () => [
      el("div", { class: "lq-result", role: "status" },
        el("div", { class: "lq-big" }, t("liveOver")),
        d.rank ? el("strong", {}, t("livePlace")(d.rank, d.players)) : null,
        el("span", {}, `${t("liveRightCount")(d.correct_count, d.asked)} · ${t("livePoints")(d.score)}`)),
      el("div", { class: "lq-podium" }, (d.podium || []).map((s, i) =>
        el("div", { class: `lq-step p${i + 1}` }, el("span", { class: "lq-place" }, s.rank), el("strong", {}, s.name), el("span", {}, t("livePoints")(s.score))))),
      el("div", { class: "actions" },
        d.game_id ? el("button", { class: "btn big", type: "button", onclick: () => leaveLive(`#review/live/${d.game_id}`) }, icon("check"), t("liveSeeAnswers")) : null,
        el("button", { class: "btn primary big", type: "button", onclick: () => leaveLive("#") }, t("liveBack"))),
    ],
  };
  fill($("#live"), el("div", { class: "lq-play" }, top, views[d.phase]()));
}

/** Streaks and badges on the home page: the class's practice streak; for a signed-in student, theirs and their badges. */
function renderAwards() {
  const box = el("div", {});
  if (!state.classId && !state.studentToken) return box;
  api("/api/student/awards").then((r) => r.json()).then((a) => {
    if (!a.class_streak) return;
    const line = (s, title, start) => el("div", { class: `streak-line${s.weeks ? "" : " off"}` },
      el("span", { class: "flame" }, icon("flame")),
      el("span", {}, s.weeks ? t("weeksRow")(title, s.weeks) : title,
        el("small", {}, s.weeks ? (s.this_week ? t("weekDone") : t("weekKeep")) : start)));
    const seen = new Set(JSON.parse(localStorageGet("seenBadges") || "[]"));
    const badges = a.badges.map((b) => el("span", { class: `badge ${b.kind}${seen.has(b.key) ? "" : " new"}`, title: state.lang === "am" ? b.earned.label_am : b.earned.label_en },
      icon("star"), b.kind === "solver" ? t("badgeSolver")(b.count) : t(b.kind === "master" ? "badgeMaster" : "badgeReader")(b.unit.title)));
    localStorageSet("seenBadges", JSON.stringify(a.badges.map((b) => b.key)));
    fill(box, el("section", { class: "awards card" },
      el("div", { class: "awards-row" },
        line(a.class_streak, a.class.label, t("classStart")),
        a.streak ? line(a.streak, t("you"), t("youStart")) : null),
      badges.length ? el("div", { class: "badges", "aria-label": t("yourBadges") }, badges) : null));
  }).catch(() => {});
  return box;
}

/** "Try again" on the home page: a signed-in student's wrong answers, per unit. */
function renderAgainCard() {
  const box = el("div", {});
  if (!state.studentToken) return box;
  api("/api/student/mistakes").then((r) => r.json()).then(({ mistakes }) => {
    if (!mistakes.length) return;
    const byUnit = new Map();
    mistakes.forEach((m) => byUnit.set(m.unit_id, (byUnit.get(m.unit_id) || 0) + 1));
    fill(box, el("section", { class: "again card" },
      el("h2", {}, icon("refresh"), t("againTitle")),
      el("p", { class: "muted" }, t("againHint")(mistakes.length)),
      el("div", { class: "again-units" }, [...byUnit].filter(([id]) => unitById(id)).map(([id, n]) => {
        const unit = unitById(id);
        return el("button", { class: "again-unit accent", style: `--h:${unitHue(unit)}`, onclick: () => go(`#again/${id}`) },
          el("span", { class: "glyph" }, unitGlyph(unit)),
          el("span", { class: "grow" }, el("strong", {}, `${t("unit")} ${unit.number}: ${unit.title}`), el("small", {}, t("againUnit")(n))),
          el("span", { class: "go" }, icon("right")));
      }))));
  }).catch(() => {});
  return box;
}

/** The exercises of one unit to try again; a right answer clears one. */
async function renderAgain(unitId) {
  const unit = unitById(unitId);
  const target = $("#exerciseWork");
  fill(target, el("div", { class: "loader" }, el("i"), el("i"), el("i")));
  let mistakes = [];
  try {
    mistakes = (await (await api("/api/student/mistakes")).json()).mistakes.filter((m) => m.unit_id === unitId);
  } catch (err) {
    fill(target, el("p", { class: "error" }, errorText(err)));
    return;
  }
  const left = new Set(mistakes.map((m) => m.key));
  const count = el("span", {}), bar = el("i");
  const finished = el("p", { class: "q-feedback ok", hidden: true }, el("strong", {}, icon("check"), t("againDone")));
  const progressNow = () => {
    count.textContent = t("againUnit")(left.size);
    bar.style.width = `${mistakes.length ? ((mistakes.length - left.size) / mistakes.length) * 100 : 100}%`;
    finished.hidden = left.size > 0;
  };
  const cards = mistakes.map((m) => {
    const q = { kind: "q", label: m.label, text: m.question, options: m.options, type: m.type, context: m.context, page: m.page,
      sectionId: m.section_id, fresh: true, onChecked: (r) => { if (r.correct) { left.delete(m.key); progressNow(); } } };
    return el("div", {}, m.context ? el("p", { class: "q-instruction" }, inline(m.context)) : null, questionBox(q));
  });
  progressNow();
  fill(target,
    el("a", { class: "back-link", href: "#practice" }, icon("left"), el("span", {}, t("allUnits"))),
    el("div", { class: "page-head" }, el("div", {}, el("h1", {}, t("againTitle")), el("p", { class: "muted" }, `${t("unit")} ${unit.number}: ${unit.title}`))),
    mistakes.length ? el("div", { class: "quiz-top" }, count, el("div", { class: "bar" }, bar)) : null,
    mistakes.length ? el("div", { class: "blk exercise content" }, cards) : el("p", { class: "muted" }, t("againNone")),
    finished);
}

/** A button to join, made prominent when the class has a game running. ``always`` false: only then.
 * Asked again on every redraw, so that a game appears while the page is open. */
function renderLiveEntry(always = true) {
  const button = () => (always ? el("a", { class: "btn", href: "#live" }, icon("game"), t("liveJoin")) : null);
  const box = keep("live", () => el("div", { class: "lq-entry" }, button()));
  api("/api/live/current").then((r) => r.json()).then((cur) => {
    fill(box, cur.code ? el("div", { class: "lq-banner" },
      el("strong", {}, t("liveNow")(cur.unit_label)),
      el("button", { class: "btn big", type: "button", onclick: () => go(`#live/${cur.code}`) }, t("liveJoinBtn"))) : button());
  }).catch(() => {});
  return box;
}

// ------------------------------------------------------------------ teacher
$("#pinForm").addEventListener("submit", (e) => {
  e.preventDefault();
  state.pin = $("#pin").value;
  localStorageSet("pin", state.pin);
  loadTeacher();
});

$("#staffForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.currentTarget, error = $("#staffError"), button = form.querySelector("button");
  error.textContent = "";
  button.disabled = true;
  try {
    const body = { username: form.elements.username.value, password: form.elements.password.value };
    const res = await (await api("/api/auth/login", { method: "POST", body: JSON.stringify(body) })).json();
    setStaffToken(res.token);
    form.reset();
    if (res.staff.must_change_password) { location.href = "/admin"; return; }   // a new password comes first
    await loadTeacher();
  } catch (err) {
    error.textContent = err.message;
  } finally {
    button.disabled = false;
  }
});

$("#staffSignOut").addEventListener("click", async () => {
  const token = state.staffToken;
  setStaffToken("");
  setKeyMode(false);
  try { await fetch("/api/auth/logout", { method: "POST", headers: { Authorization: `Bearer ${token}` } }); } catch { /* signed out here anyway */ }
  loadTeacher();
});

/** Asks for a staff sign-in, or for the shared PIN while the school has no staff accounts. */
async function askWhoTeaches() {
  state.health ||= await (await api("/api/health")).json();
  $(state.health.school_configured ? "#staffForm" : "#pinForm").classList.remove("hidden");
  $("#teacher").replaceChildren();
}

async function loadTeacher() {
  const box = $("#teacher");
  $("#staffForm").classList.add("hidden");
  $("#staffSignOut").classList.toggle("hidden", !state.staffToken);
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
                        try {
                          await api("/api/teacher/visibility", { method: "POST", body: JSON.stringify({ unit_id: u.id, hidden: !e.target.checked }) });
                          await loadLibrary();
                        } catch (err) {
                          alert(errorText(err));
                          loadTeacher();                        // show the real setting again
                        }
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
      $("#staffSignOut").classList.add("hidden");
      await askWhoTeaches();
    } else {
      box.replaceChildren(el("p", { class: "error" }, errorText(err)));
    }
  }
}


// ------------------------------------------------------------ class and sign-in
// Students sign in with the student ID and password the school gives them on a card,
// and choose their own password at first. Teachers use the same form (with their
// username) and go on to /admin. Schools without sign-in let students pick their class.
async function loadClasses() {
  try {
    const data = await (await api("/api/student/classes", { headers: {} })).json();
    state.classes = data.classes;
    state.studentMode = data.student_mode;
    state.tutoring = !!data.tutoring;
  } catch { state.classes = []; }
  if (!state.studentToken && state.classId && !state.classes.some((c) => c.id === state.classId)) setClass("");
}

/** The class or group the student is learning in now. */
function currentClass() {
  return [...(state.myClasses || []), ...state.classes].find((c) => c.id === state.classId) || null;
}

function setClass(id) {
  if (id !== state.classId) state.grade = null;
  state.classId = id;
  localStorageSet("classId", id);
}

/** A signed-in student (``session`` as /api/login and /api/student/me give it), or nobody. */
function setStudent(session) {
  state.studentToken = session?.token || (session ? state.studentToken : "");
  state.student = session ? { name: session.student.full_name.split(" ")[0], login_id: session.student.login_id } : null;
  state.myClasses = session?.classes || [];
  state.mustChange = !!session?.must_change_password;
  sessionStorageSet("studentToken", state.studentToken);
  localStorageSet("student", JSON.stringify(state.student));
  changeLearner();
  if (session) setClass(session.class.id);
  else if (!state.classes.some((c) => c.id === state.classId)) setClass("");   // a group is only for its members
  renderWho();
}

/** Who is signed in, from the server (the token may have ended). */
async function loadMe() {
  if (!state.studentToken) return;
  try {
    setStudent(await (await api("/api/student/me")).json());
  } catch { /* a 401 already signed the student out */ }
}

async function loadWork() {
  state.work = [];
  if (!state.classId && !state.studentToken) return;
  const who = progressOf;
  try {
    const home = await (await api("/api/student/home")).json();
    if (who !== progressOf) return;                    // another student has signed in meanwhile
    state.work = home.assignments;
    // Lessons finished and quizzes taken on another computer count here too.
    home.completed_sections.forEach((id) => { progress.read[id] = 1; });
    Object.entries(home.best_scores).forEach(([id, pct]) => { progress.best[id] = Math.max(progress.best[id] ?? 0, pct); });
    saveProgress();
    if (state.studentToken) Object.keys(progress.read).filter((id) => progress.read[id] === 2).forEach(sendRead);
  } catch { /* the page still works without class work */ }
}

/** The top-bar chip: class and student; opens the student's page of classes (or sign-in). */
function renderWho() {
  const btn = $("#classBtn");
  btn.onclick = () => { location.hash = state.studentToken || state.studentMode !== "signed_in" ? "#class" : "#signin"; };
  const cls = currentClass();
  btn.hidden = !state.classes.length && !state.studentToken;
  const label = state.student ? [cls?.label, state.student.name].filter(Boolean).join(" · ") : cls ? cls.label : t("signIn");
  fill(btn, icon("user"), el("span", {}, label));
}

async function signOutStudent() {
  await api("/api/student/logout", { method: "POST" }).catch(() => {});
  setStudent(null);
}

/** After signing in, joining or switching: the new session, then the student's page. */
async function startSession(session, password = "") {
  setStudent(session);
  sessionStorageSet("noClass", "");
  state.cardPassword = password;            // so the first password change does not ask for it again
  if (state.mustChange) { go("#password"); return; }
  await Promise.all([loadLibrary(), loadContests()]);      // an exam held for whoever was here before may not be theirs
  go("#");
}

function renderSignIn() {
  const box = $("#classPicker");
  const error = el("p", { class: "error", role: "alert" });
  const id = el("input", { name: "username", autocomplete: "username", required: true, autocapitalize: "off", spellcheck: "false" });
  const password = el("input", { name: "password", type: "password", autocomplete: "current-password", required: true });
  const form = el("form", { class: "signin-form", onsubmit: async (e) => {
    e.preventDefault();
    error.textContent = "";
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      const res = await (await api("/api/login", { method: "POST", headers: {},
        body: JSON.stringify({ username: id.value.trim(), password: password.value }) })).json();
      if (res.kind === "staff") {             // a teacher: the staff pages
        sessionStorageSet("staffToken", res.token);
        location.href = "/admin";
        return;
      }
      await startSession(res, password.value);
    } catch (err) {
      error.textContent = errorText(err);
      password.value = "";
      password.focus();
    } finally { button.disabled = false; }
  } },
    el("label", { class: "field" }, el("span", {}, t("idOrUsername")), id),
    el("label", { class: "field" }, el("span", {}, t("password")), password),
    error,
    el("button", { class: "btn primary big", type: "submit" }, t("signIn")));
  const skip = el("button", { class: "link muted-link", onclick: async () => {
    sessionStorageSet("noClass", "1");
    if (state.studentMode !== "signed_in") { go("#class"); return; }
    renderWho();
    await loadLibrary();
    go("#");
  } }, state.studentMode === "signed_in" ? t("skipSignIn") : t("chooseClass"));
  fill(box,
    el("div", { class: "picker-head" }, el("h1", {}, t("signIn")), el("p", { class: "muted" }, t("signInHint"))),
    form, el("p", { class: "muted small" }, t("forgotPassword")), skip);
  id.focus();
}

function renderPasswordChange() {
  const box = $("#classPicker");
  if (!state.studentToken) { go("#signin"); return; }
  const error = el("p", { class: "error", role: "alert" });
  const field = (label, name, auto, value = "") => el("label", { class: "field", hidden: !!value }, el("span", {}, label),
    el("input", { name, type: "password", autocomplete: auto, required: true, value }));
  const form = el("form", { class: "signin-form", onsubmit: async (e) => {
    e.preventDefault();
    const [current, fresh, again] = ["current", "fresh", "again"].map((n) => form.elements[n].value);
    if (fresh !== again) { error.textContent = t("passwordsDiffer"); return; }
    try {
      await api("/api/student/password", { method: "POST", body: JSON.stringify({ current_password: current, new_password: fresh }) });
      state.cardPassword = "";
      await loadMe();
      await loadLibrary();
      go("#");
    } catch (err) { error.textContent = errorText(err); }
  } },
    field(t("currentPassword"), "current", "current-password", state.mustChange ? state.cardPassword : ""),
    field(t("newPassword"), "fresh", "new-password"),
    field(t("repeatPassword"), "again", "new-password"),
    error,
    el("button", { class: "btn primary big", type: "submit" }, t("savePassword")));
  fill(box,
    state.mustChange ? null : el("a", { class: "back-link", href: "#class" }, icon("left"), el("span", {}, t("whereYouLearn"))),
    el("div", { class: "picker-head" }, el("h1", {}, t("choosePassword")), el("p", { class: "muted" }, t("choosePasswordHint"))),
    form,
    state.mustChange ? el("button", { class: "link muted-link", onclick: async () => { await signOutStudent(); go("#signin"); } }, t("signOut")) : null);
  form.querySelector("input:not([type=hidden])" + (state.mustChange && state.cardPassword ? "[name=fresh]" : "")).focus();
}

/** Signed in: where the student learns (their class and groups), joining a group, password, sign out.
 * Without sign-in: the classes to choose from. */
async function renderClassPicker() {
  const box = $("#classPicker");
  if (state.studentToken) {
    const tile = (c) => el("button", { class: `class-tile${c.id === state.classId ? " current" : ""}`, onclick: async () => {
      if (c.id === state.classId) { go("#"); return; }
      try {
        await startSession(await (await api("/api/student/switch", { method: "POST", body: JSON.stringify({ class_id: c.id }) })).json());
      } catch (err) { box.append(el("p", { class: "error", role: "alert" }, errorText(err))); }
    } }, el("span", {}, c.label), c.group ? el("small", {}, t("groupLabel")) : null);
    fill(box,
      el("div", { class: "picker-head" }, el("h1", {}, state.student?.name || ""),
        el("p", { class: "muted" }, `${t("studentId")} ${state.student?.login_id || ""}`)),
      el("h2", { class: "picker-sub" }, t("whereYouLearn")),
      el("div", { class: "class-grid" }, (state.myClasses || []).map(tile)),
      el("div", { class: "picker-actions" },
        state.tutoring ? el("a", { class: "btn", href: "#group" }, icon("user"), el("span", {}, t("joinGroup"))) : null,
        el("a", { class: "btn", href: "#password" }, el("span", {}, t("changePassword"))),
        el("button", { class: "btn", onclick: async () => { await signOutStudent(); await loadLibrary(); go("#signin"); } }, t("signOut"))));
    return;
  }
  if (state.studentMode === "signed_in" && !sessionStorageGet("noClass")) { go("#signin"); return; }
  fill(box,
    el("div", { class: "picker-head" }, el("h1", {}, t("chooseClass")), el("p", { class: "muted" }, t("chooseClassHint"))),
    el("div", { class: "class-grid" }, state.classes.map((c) =>
      el("button", { class: `class-tile${c.id === state.classId ? " current" : ""}`, onclick: async () => {
        setClass(c.id);
        sessionStorageSet("noClass", "");
        renderWho();
        await loadLibrary();
        go("#");
      } }, c.label))),
    el("a", { class: "btn", href: "#signin" }, t("signIn")),
    el("button", { class: "link muted-link", onclick: async () => {
      setClass("");
      sessionStorageSet("noClass", "1");
      renderWho();
      await loadLibrary();
      go("#");
    } }, t("noClass")));
}

/** Join a tutoring group with the code the tutor gave. Only for signed-in students. */
async function renderJoinGroup(code) {
  const box = $("#classPicker");
  if (!state.studentToken) { go("#signin"); return; }
  const back = el("a", { class: "back-link", href: "#class" }, icon("left"), el("span", {}, t("whereYouLearn")));
  if (!code) {
    const field = el("input", { class: "code-input", inputmode: "numeric", maxlength: "6", autocomplete: "off", "aria-label": t("groupCode"), placeholder: "000000" });
    const form = el("form", { class: "join-form", onsubmit: (e) => { e.preventDefault(); go(`#group/${field.value.trim()}`); } },
      field, el("button", { class: "btn primary", type: "submit" }, t("find")));
    fill(box, back, el("div", { class: "picker-head" }, el("h1", {}, t("joinGroup")), el("p", { class: "muted" }, t("groupCodeHint"))), form);
    field.focus();
    return;
  }
  const again = el("a", { class: "back-link", href: "#group" }, icon("left"), el("span", {}, t("joinGroup")));
  let found;
  try {
    found = await (await api(`/api/student/groups/${encodeURIComponent(code)}`)).json();
  } catch (err) {
    fill(box, again, el("p", { class: "error" }, errorText(err)));
    return;
  }
  const error = el("p", { class: "error", role: "alert" });
  fill(box, again,
    el("div", { class: "picker-head" }, el("h1", {}, found.group.label), el("p", { class: "muted" }, t("withTutor")(found.tutor))),
    el("button", { class: "btn primary big", onclick: async () => {
      try {
        await startSession(await (await api(`/api/student/groups/${encodeURIComponent(code)}/join`, { method: "POST" })).json());
      } catch (err) { error.textContent = errorText(err); }
    } }, t("join")),
    error);
}

const WORK_LABEL = { section: "workRead", quiz: "workQuiz", exercises: "workExercises" };

/** The exercises a teacher chose, on one page, checked like those in the lesson. */
function renderExerciseWork(work) {
  const total = work.exercises.length, tried = new Set(work.exercises.flatMap((e, i) => (e.tried ? [i] : [])));
  const bar = el("i"), count = el("span", {});
  const finished = el("p", { class: "q-feedback ok", hidden: true }, el("strong", {}, icon("check"), t("allTried")));
  const progressNow = () => {
    bar.style.width = `${(tried.size / total) * 100}%`;
    count.textContent = t("triedOf")(tried.size, total);
    finished.hidden = tried.size < total;
  };
  let group = null, context = null;
  const cards = work.exercises.flatMap((e, i) => {
    const intro = [];
    if (e.group !== group) { group = e.group; context = null; intro.push(el("h3", {}, group)); }
    if (e.context !== context) { context = e.context; if (context) intro.push(el("p", { class: "q-instruction" }, inline(context))); }
    return [...intro, questionBox({ kind: "q", label: e.label, text: e.question, options: e.options, type: e.type, context: e.context, page: e.page,
      sectionId: work.section?.id, onChecked: () => { tried.add(i); progressNow(); loadWork(); } })];
  });
  progressNow();
  fill($("#exerciseWork"),
    state.studentToken ? el("a", { class: "back-link", href: "#mywork/todo" }, icon("left"), el("span", {}, t("placeWork")))
      : el("a", { class: "back-link", href: "#" }, icon("left"), el("span", {}, t("allUnits"))),
    el("div", { class: "page-head" }, el("div", {}, el("h1", {}, work.title), work.note ? el("p", { class: "muted" }, work.note) : null)),
    el("div", { class: "quiz-top" }, count, el("div", { class: "bar" }, bar)),
    el("div", { class: "blk exercise content" }, cards), finished,
    el("p", {}, el("a", { class: "btn", href: unitHash(work.unit.id, "lessons", work.section?.id) }, icon("book"), t("openLesson"))));
}

/** "Work from your teacher" on the home page. */
function renderWork() {
  if (!state.work.length) return null;
  return el("section", { class: "work card" },
    el("h2", {}, t("yourWork")),
    el("ul", {}, state.work.map((w) => {
      const done = w.status?.done;
      const due = w.due_on ? (state.lang === "am" ? w.due_on.label_am : w.due_on.label_en) : "";
      return el("li", {}, el("button", { class: `work-item${done ? " done" : ""}`, onclick: () => go(`#work/${w.id}`), disabled: !unitById(w.unit?.id) },
        el("span", { class: `chip ${w.kind === "section" ? "" : "accented"}` }, t(WORK_LABEL[w.kind] || "workRead")),
        el("span", { class: "grow" }, el("strong", {}, w.title),
          el("small", { class: "muted" }, [w.note, due ? t("due")(due) : ""].filter(Boolean).join(" · "))),
        done ? el("span", { class: "chip good" }, w.status.total ? `${w.status.best_score}/${w.status.total}` : t("done"))
          : w.status?.tried ? el("span", { class: "chip" }, `${w.status.tried}/${w.exercise_count}`) : icon("right")));
    })));
}

// ----------------------------------------------------------------- contests
// The page of one contest is in student/contest.js.
// Times come with the server's "now": countdowns follow the server's clock, not the device's.
const serverNow = () => Date.now() / 1000 + state.clockOffset;
const LETTERS = "ABCDEFGHIJ";

function clockText(seconds) {
  const s = Math.max(0, Math.round(seconds)), hh = Math.floor(s / 3600), mm = Math.floor((s % 3600) / 60), ss = s % 60;
  const two = (n) => String(n).padStart(2, "0");
  if (s >= 86400) return `${Math.round(s / 86400)} d`;
  return hh ? `${hh}:${two(mm)}:${two(ss)}` : `${mm}:${two(ss)}`;
}

/** The class's contests, and whether an exam closes the rest of the page. */
async function loadContests(again = false) {
  try {
    const r = await (await api("/api/student/contests")).json();
    state.clockOffset = r.now - Date.now() / 1000;
    const before = state.exam;
    state.contests = r.contests;
    state.exam = r.exam;
    if (again && r.exam && r.exam !== before) go(`#contest/${r.exam}`);
    else if (again && state.view === "home") renderHome();
  } catch { /* not set up, or signed out: no contests */ }
}

/** The student's 1-to-5 group. A leader also sees the units each member is struggling with. */
function renderPeerGroup() {
  if (!state.studentToken) return null;
  const box = el("div", {});
  api("/api/student/peer-group").then((r) => r.json()).then(({ group: g }) => {
    if (!g) return;
    fill(box, el("section", { class: "work card peer-group" },
      el("h2", {}, t("peerTitle")(g.number)),
      el("p", { class: "muted" }, g.is_leader ? t("peerYouLead") : g.leader ? t("peerLeader")(g.leader) : ""),
      el("ul", {}, g.members.map((m) => el("li", {},
        el("span", { class: "grow" }, m.leader ? `★ ${m.full_name}` : m.full_name),
        g.is_leader && m.struggling?.length
          ? el("span", { class: "peer-units" }, el("small", { class: "muted" }, t("peerHelpWith")),
              m.struggling.map((u) => el("span", { class: "chip", title: u.title }, `${t("unit")} ${u.number}`)))
          : null)))));
  }).catch(() => {});
  return box;
}

/** Grade 8 students: a countdown to the exam and an estimate of how ready they are. */
const VERDICTS = { ready: ["good", "rdReady"], almost: ["warn", "rdAlmost"], not_yet: ["bad", "rdNotYet"], too_little: ["", "rdTooLittle"] };
function renderReadinessCard() {
  if (!state.studentToken || state.exam) return null;
  const box = el("div", {});
  api("/api/student/readiness").then((r) => r.json()).then(({ readiness: r, exam, work_on: workOn }) => {
    if (!r || state.exam) return;
    const [tone, label] = VERDICTS[r.verdict] || VERDICTS.too_little;
    const countdown = exam && exam.days_left >= 0
      ? el("div", { class: "readiness-count" },
          el("strong", {}, exam.days_left === 0 ? t("rdToday") : exam.days_left === 1 ? t("rdTomorrow") : t("rdDays")(exam.days_left)),
          el("small", { class: "muted" }, state.lang === "am" ? exam.label_am : exam.label_en))
      : null;
    fill(box, el("section", { class: "work card readiness" },
      el("h2", {}, t("rdTitle")),
      countdown,
      el("div", { class: "readiness-main" },
        el("span", { class: `chip readiness-chip ${tone}` }, t(label)),
        r.score !== null && r.score !== undefined
          ? el("span", { class: "readiness-score" }, el("strong", {}, `${r.score}%`), el("small", { class: "muted" }, t("rdScore")))
          : null),
      r.verdict === "too_little" ? el("p", {}, t("rdTooLittleNote")) : null,
      el("p", { class: "readiness-facts muted" },
        el("span", {}, t("rdUnits")(r.units_counted, r.units)),
        r.latest_mock ? el("span", {}, t("rdMock")(r.latest_mock.right, r.latest_mock.total)) : null),
      workOn?.length
        ? el("div", { class: "readiness-units" },
            el("small", { class: "muted" }, t("rdWorkOn")),
            el("div", {}, workOn.map((u) => el("button", { class: "readiness-unit", onclick: () => go(unitHash(u.id)) },
              el("span", { class: "eyebrow" }, `${t("grade")} ${u.grade} · ${t("unit")} ${u.number}`),
              el("span", {}, u.title), icon("right")))))
        : null,
      el("p", { class: "readiness-note muted" }, t("rdNote"))));
  }).catch(() => {});
  return box;
}

// ----- Questions for the teacher
let teacherAnswers = null;      // { token, data }: the last answer from the server, so the card does not jump on a redraw

function renderQuestionsCard() {
  if (!state.studentToken || state.exam) return null;
  const box = el("div", {}), token = state.studentToken;
  const draw = (data) => fill(box, questionsCard(data, load));
  const load = () => api("/api/student/questions").then((r) => r.json())
    .then((data) => { teacherAnswers = { token, data }; draw(data); }).catch(() => {});
  if (teacherAnswers?.token === token) draw(teacherAnswers.data);
  load();
  return box;
}

function questionsCard(d, reload) {
  const mine = [...d.waiting.map((q) => waitingItem(q, reload)), ...d.answered.map(answerItem)];
  if (!mine.length && !d.from_class.length) return null;
  const part = (title, items) => (items.length ? [el("h3", {}, title), el("ul", {}, items)] : null);
  return el("section", { class: "work card teacher-q" }, el("h2", {}, t("tqTitle")),
    part(t("tqMine"), mine), part(t("tqClass"), d.from_class.map(answerItem)));
}

/** "1.2 Relations", opening that lesson when the class can still read it. */
function questionPlace({ unit, section }) {
  if (!unit) return null;
  const label = section ? secLabel(section) : `${t("unit")} ${unit.number}: ${unit.title}`;
  return unitById(unit.id)
    ? el("a", { class: "teacher-q-place", href: unitHash(unit.id, "lessons", section?.id) }, label)
    : el("span", { class: "teacher-q-place muted" }, label);
}

function waitingItem(q, reload) {
  const remove = async () => {
    if (!window.confirm(t("tqDeleteSure"))) return;
    try { await api(`/api/student/questions/${encodeURIComponent(q.id)}`, { method: "DELETE" }); } catch { /* answered meanwhile: shown below */ }
    reload();
  };
  return el("li", {},
    el("div", { class: "teacher-q-top" }, questionPlace(q), el("span", { class: "chip" }, t("tqWaiting"))),
    el("p", { class: "teacher-q-text" }, q.text),
    el("button", { class: "link", type: "button", onclick: remove }, t("tqDelete")));
}

function answerItem(a) {
  return el("li", {},
    el("div", { class: "teacher-q-top" }, questionPlace(a), el("span", { class: "chip good" }, t("tqAnswered"))),
    a.questions.map((text) => el("p", { class: "teacher-q-text" }, text)),
    el("div", { class: "teacher-q-answer" }, el("small", {}, t("tqTeacher")), el("p", {}, a.answer)),
    a.whole_class ? null : el("small", { class: "muted" }, t("tqOnlyYou")));
}

/** Opens the box to write to the teacher; only for students who signed in. */
function askTeacherButton(cls, unit, section, text = "") {
  if (!state.studentToken) return null;
  return el("button", { class: cls, type: "button", onclick: () => openAskTeacher(unit, section, text) }, icon("user"), t("tqAsk"));
}

/** A box to write to the teacher, with what was already answered about this lesson above it. */
async function openAskTeacher(unit, section, text) {
  const query = section ? `?section_id=${encodeURIComponent(section.id)}` : "";
  let about = { answered: [], length: [5, 500] };
  try {
    about = await (await api(`/api/student/questions/about/${encodeURIComponent(unit.id)}${query}`)).json();
  } catch (err) { if ([401, 409].includes(err.status)) return; /* signed out, or an exam began: api() moves on */ }
  const [min, max] = about.length;
  const input = el("textarea", { id: "teacherQuestion", rows: 4, required: true, minlength: min, maxlength: max });
  const left = el("small", { class: "muted" }), error = el("p", { class: "error", role: "alert" });
  const count = () => { left.textContent = t("tqLeft")(max - input.value.length); };
  input.value = text.slice(0, max);
  input.addEventListener("input", count);
  count();
  const send = el("button", { class: "btn primary", type: "submit" }, icon("send"), t("tqSend"));
  const close = () => dialog.close();
  const form = el("form", { onsubmit: async (e) => {
    e.preventDefault();
    send.disabled = true;
    error.textContent = "";
    try {
      await api("/api/student/questions", { method: "POST",
        body: JSON.stringify({ unit_id: unit.id, section_id: section?.id || null, text: input.value.trim() }) });
      fill(dialog, el("p", { role: "status" }, t("tqSent")),
        el("div", { class: "actions" }, el("button", { class: "btn primary", type: "button", onclick: close }, t("tqClose"))));
    } catch (err) {
      if (err.status === 401 || state.exam) close();
      error.textContent = errorText(err);
      send.disabled = false;
    }
  } },
    el("label", { for: "teacherQuestion" }, t("tqLabel")), input, left,
    el("p", { class: "muted" }, t("tqPrivacy")), error,
    el("div", { class: "actions" }, el("button", { class: "btn", type: "button", onclick: close }, t("tqCancel")), send));
  const dialog = el("dialog", { class: "teacher-q ask-teacher" },
    el("h2", {}, t("tqAsk")),
    el("p", { class: "muted" }, section ? secLabel(section) : `${t("unit")} ${unit.number}: ${unit.title}`),
    about.answered.length ? el("div", { class: "teacher-q-before" }, el("p", {}, el("strong", {}, t("tqReadFirst"))),
      el("ul", {}, about.answered.map(answerItem))) : null,
    form);
  dialog.addEventListener("close", () => dialog.remove());
  dialog.addEventListener("click", (e) => { if (e.target.closest("a")) close(); });   // a link to a lesson
  if (document.querySelector("dialog.ask-teacher")) return;        // pressed twice while loading
  document.body.append(dialog);
  dialog.showModal();
  if (!about.answered.length) input.focus();
}
// (end: Questions for the teacher)

// ----- Daily problem and class league
/** A signed-in student's problem of the day, answered once. The league is on Practice (student/places.js). */
function renderDailyCard() {
  if (!state.studentToken || state.exam) return null;
  const box = el("div", {});
  const load = async (note) => {
    const { problem: d } = await (await api("/api/student/league")).json();
    if (d) draw(d, note); else fill(box);
  };
  const send = async (d, choice) => {
    box.querySelectorAll(".contest-opt").forEach((b) => { b.disabled = true; });
    try {
      draw((await (await api("/api/student/league/answer", { method: "POST", body: JSON.stringify({ problem_id: d.id, choice }) })).json()).problem);
    } catch (err) {
      // 409: a new day has started, or it was answered on another device. Show how things are now.
      if (err.status === 409) await load(t("dpChanged")).catch(() => {});
      else draw(d, errorText(err));
    }
  };
  const draw = (d, note) => fill(box, el("section", { class: "work card daily" },
    el("div", { class: "daily-head" }, el("h2", {}, t("dpTitle")),
      d.streak ? el("span", { class: "chip star" }, icon("flame"), t("dpDays")(d.streak)) : null),
    note && !d.result ? el("p", { class: "daily-note", role: "status" }, note) : null,
    d.unit ? el("small", { class: "muted" }, `${t("unit")} ${d.unit.number}: ${d.unit.title}`) : null,
    el("div", { class: "daily-q" }, inline(d.question)),
    el("div", { class: "contest-opts" }, d.options.map((text, i) => dailyOption(d, text, i, () => send(d, i)))),
    d.result ? dailyResult(d.result) : el("small", { class: "muted" }, t("dpOnce"))));
  load().catch(() => {});
  return box;
}

function dailyOption(d, text, i, onclick) {
  const r = d.result;
  const mark = !r ? "" : i === r.right ? " right" : i === r.choice ? " wrong" : " dim";
  return el("button", { class: `contest-opt${mark}`, type: "button", disabled: !!r, onclick },
    el("span", { class: "contest-letter" }, LETTERS[i]), el("span", {}, inline(text)));
}

const dailyResult = (r) => el("div", { class: `q-feedback ${r.correct ? "ok" : "neutral"}`, role: "status" },
  el("strong", {}, r.correct ? icon("check") : null, t(r.correct ? "dpRight" : "dpWrong")),
  r.explanation ? el("span", {}, inline(r.explanation)) : null,
  el("small", {}, `${t("dpPoints")(r.points)} · ${t("dpTomorrow")}`));

/** The league of the student's grade; with one class there is nobody to play against. */
function dailyLeague(d) {
  if (d.league.week.length < 2) return null;
  const list = el("ol", {});
  const show = (rows) => fill(list, rows.map((r) => el("li", { class: r.class_id === d.class_id ? "me" : "" },
    el("span", { class: "rank" }, r.average ? String(r.rank) : "–"),
    el("span", { class: "grow" }, el("strong", {}, r.label), el("small", { class: "muted" }, t("dpTookPart")(r.took_part, r.students))),
    el("span", { class: "daily-average" }, el("strong", {}, r.average.toFixed(1)), el("small", { class: "muted" }, t("dpAverage"))))));
  const tabs = [["dpWeek", d.league.week], ["dpTerm", d.league.term]].filter(([, rows]) => rows.length)
    .map(([label, rows]) => el("button", { type: "button", onclick: (e) => {
      tabs.forEach((b) => b.classList.toggle("active", b === e.currentTarget));
      show(rows);
    } }, t(label)));
  tabs[0].classList.add("active");
  show(d.league.week);
  return el("div", { class: "contest-standings daily-league" },
    el("div", { class: "daily-head" }, el("h3", {}, t("dpLeague")), tabs.length > 1 ? el("div", { class: "pills" }, tabs) : null), list);
}
// (end: Daily problem and class league)

function renderContestsCard(contests = state.contests) {
  if (!contests.length) return null;
  return el("section", { class: "work card contests-card" },
    el("h2", {}, t("contests")),
    el("ul", {}, contests.map((c) => {
      const note = c.phase === "running" ? t("contestEndsIn")(clockText(c.ends_at - serverNow()))
        : c.phase === "upcoming" ? t("contestStartsAt")(new Date((c.starts_at - state.clockOffset) * 1000).toLocaleString([], { weekday: "short", hour: "2-digit", minute: "2-digit" }))
        : t("contestEnded");
      const kind = c.kind === "mock" && c.phase === "running" ? `${t("contestMock")} · ` : "";
      return el("li", {}, el("button", { class: `work-item${c.phase === "ended" ? " done" : ""}`, onclick: () => go(`#contest/${c.id}`) },
        el("span", { class: `chip ${c.phase === "running" ? "good" : c.exam_mode ? "star" : "accented"}` },
          c.phase === "running" ? t("contestRunning") : contestKind(c)),
        el("span", { class: "grow" }, el("strong", {}, c.title),
          el("small", { class: "muted" }, `${kind}${t("contestProblems")(c.problems, c.duration_minutes)} · ${c.finished && c.phase === "running" ? t("contestHandedIn") : note}`)),
        el("span", { class: "chip" }, c.phase === "ended" ? t("contestResults") : t("contestOpen"))));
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

/** A scanned sign-in card opens "#card=<student ID>.<temporary password>". */
async function signInWithCard() {
  const [loginId, password] = location.hash.startsWith("#card=") ? location.hash.slice(6).split(".") : [];
  if (!password) return;
  history.replaceState(null, "", location.pathname);           // the password does not stay in the address bar
  try {
    if (state.studentToken) await signOutStudent();
    const res = await (await api("/api/login", { method: "POST", headers: {}, body: JSON.stringify({ username: loginId, password }) })).json();
    setStudent(res);
    state.cardPassword = password;
  } catch { location.hash = "#signin"; }                       // an old card: type the ID and password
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
    await loadMe();
    renderWho();
    const free = /^#(teacher|live|signin)/.test(location.hash);   // a live quiz needs only its code
    if (state.mustChange) location.hash = "#password";
    else if (!state.studentToken && !free && !sessionStorageGet("noClass")) {
      if (state.studentMode === "signed_in") location.hash = "#signin";
      else if (state.classes.length && !state.classId) location.hash = "#class";
    }
    if (!state.mustChange) await Promise.all([loadLibrary(), loadContests()]);
    route();
    setInterval(() => { if (!state.mustChange && state.view !== "contest") loadContests(true); }, 30000);
    state.health = await (await api("/api/health")).json();
    renderStatus();
    $("#staffLink").href = state.health.school_configured ? "/admin" : "#teacher";
  } catch (err) {
    $("#home").replaceChildren(el("p", { class: "error" }, errorText(err)));
  }
}
boot();
