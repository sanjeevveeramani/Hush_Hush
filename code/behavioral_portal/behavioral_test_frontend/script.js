const API_BASE = "http://127.0.0.1:5000";

let candidate = { name: "", email: "" };
let questions = [];
let answers = {};
let currentIndex = 0;

const TEST_DURATION = 20 * 60; // ⏳ 10 minutes (in seconds)
let timeRemaining = TEST_DURATION;
let timerInterval = null;

const infoPage = document.getElementById("candidate-info");
const descriptionSection = document.getElementById("description-section");
const questionsSection = document.getElementById("questions-section");
const thankYouPage = document.getElementById("thank-you");

// Select the button by its new ID
const startBtn = document.getElementById("start-btn");
const beginTestBtn = document.getElementById("begin-test-btn");

const timerDisplay = document.getElementById("timer");
const progressBar = document.getElementById("progress");
const optionsContainer = document.getElementById("options-container");
const questionText = document.getElementById("question-text");
const prevBtn = document.getElementById("prev-btn");
const nextBtn = document.getElementById("next-btn");

const nameInput = document.getElementById("name");
const emailInput = document.getElementById("email");

function validateEmail(email) {
  const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return re.test(email);
}

function startTimer() {
  timeRemaining = TEST_DURATION;
  updateTimerDisplay();

  timerInterval = setInterval(() => {
    timeRemaining--;
    updateTimerDisplay();

    if (timeRemaining <= 0) {
      clearInterval(timerInterval);
      alert("⏳ Time is up! Your answers will be submitted automatically.");
      submitAnswers();
    }
  }, 1000);
}

// ✅ Update the timer text on screen
function updateTimerDisplay() {
  const minutes = Math.floor(timeRemaining / 60);
  const seconds = timeRemaining % 60;
  timerDisplay.textContent = `${minutes}:${seconds.toString().padStart(2, "0")}`;
}

async function loadQuestions() {
  try {
    const res = await fetch(`${API_BASE}/questions`);
    questions = await res.json();
    if (questions.length > 0) {
      showQuestion(0);
      updateProgress();
      startTimer(); // 🔥 Start timer when questions load
    }
  } catch (err) {
    console.error("Error fetching questions:", err);
    questionText.textContent = "Error loading questions. Please try again later.";
  }
}

function showQuestion(index) {
  const q = questions[index];
  questionText.textContent = `Q${index + 1}: ${q.scenario}`;
  optionsContainer.innerHTML = q.options
    .map(
      (opt) => `
      <div class="option ${answers[q.question_id] === opt.option_id ? "selected" : ""}"
           data-qid="${q.question_id}" data-oid="${opt.option_id}">
        ${opt.label}. ${opt.text}
      </div>`
    )
    .join("");

  document.querySelectorAll(".option").forEach((opt) => {
    opt.addEventListener("click", () => {
      const qid = parseInt(opt.getAttribute("data-qid"));
      const oid = parseInt(opt.getAttribute("data-oid"));
      answers[qid] = oid;
      showQuestion(currentIndex);
      updateProgress();
    });
  });

  prevBtn.style.visibility = index === 0 ? "hidden" : "visible";
  nextBtn.textContent = index === questions.length - 1 ? "Submit" : "Next";
}

function updateProgress() {
  const answeredCount = Object.keys(answers).length;
  const percent = (answeredCount / questions.length) * 100;
  progressBar.style.width = `${percent}%`;
}



async function submitAnswers() {
  clearInterval(timerInterval); // ✅ Stop timer when submitting
  if (Object.keys(answers).length !== questions.length) {
   // allow submission even if incomplete
    console.warn("Some questions unanswered. Submitting anyway due to timer or user action.");
  }
  
  const payload = {
    candidate,
    answers: Object.keys(answers).map((qid) => ({
      question_id: parseInt(qid),
      option_id: answers[qid],
    })),
  };

 console.log("Submit payload", JSON.stringify(payload, null, 2));

  try {
    const res = await fetch(`${API_BASE}/submit`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    const data = await res.json();
    if (res.ok) {
      infoPage.classList.add("hidden");
      descriptionSection.classList.add("hidden");
      questionsSection.classList.add("hidden");
      thankYouPage.classList.remove("hidden");
      
      let message;
      if (data.passed_test) {
        message = `
          <h2>✅ Congratulations!</h2>
          <p>Your performance was impressive, and you have been selected for the next round of our recruitment process.</p>
          <p><strong>Total Score:</strong> ${data.total_score}</p>
        `;
      } else {
        message = `
          <h2>Thank you for completing the test!</h2>
          <p>Your responses have been submitted successfully.</p>
        `;
      }
      
      thankYouPage.innerHTML = message;
      
    } else {
      alert("Error submitting: " + data.error);
    }
  } catch (err) {
    console.error("Submission error:", err);
    alert("An error occurred during submission. Please try again.");
  }
}

document.addEventListener("DOMContentLoaded", () => {
  // Step 1 → Step 2 (Show Test Description)
  if (startBtn) {
    startBtn.addEventListener("click", () => {
      const name = nameInput.value.trim();
      const email = emailInput.value.trim();

      if (!name || !email) {
        alert("Please fill in all fields.");
        return;
      }
      if (!validateEmail(email)) {
        alert("Please enter a valid email address.");
        return;
      }

      candidate = { name, email };
      infoPage.classList.add("hidden");
      descriptionSection.classList.remove("hidden");
    });
  }

  // Step 2 → Step 3 (Begin Questions)
  if (beginTestBtn) {
    beginTestBtn.addEventListener("click", () => {
      descriptionSection.classList.add("hidden");
      questionsSection.classList.remove("hidden");
      loadQuestions();
    });
  }

  // Question Navigation
  if (prevBtn) {
    prevBtn.addEventListener("click", () => {
      if (currentIndex > 0) {
        currentIndex--;
        showQuestion(currentIndex);
      }
    });
  }

  if (nextBtn) {
    nextBtn.addEventListener("click", () => {
      if (currentIndex < questions.length - 1) {
        const currentQid = questions[currentIndex].question_id;
        if (!answers[currentQid]) {
          alert("Please select an option before proceeding.");
          return;
        }
        currentIndex++;
        showQuestion(currentIndex);
      } else {
        submitAnswers();
      }
    });
  }
});