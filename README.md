# 天天華語 Tiantian Chinese

**A web app for learning Traditional Chinese and preparing for the TOCFL, with AI built in**

| Item | Details |
|---|---|
| Course | **BA5077 AIoT產品發展實作** (AIoT Product Development) |
| Student ID | **115481603** |
| Name | **Le Thi Thuy Duong** (黎氏垂楊), PhD program, Department of Business Administration, NCU |
| Instructor | **劉書銘 (Prof. Samuel Liu)** |
| Proposal slides | [slides/Tiantian_Chinese_Proposal_2026-11.pptx](slides/Tiantian_Chinese_Proposal_2026-11.pptx) (presented on November 10) |

![Tiantian Chinese home page](evidence/02_home.png)

---

## 1. About the project

Foreign students and workers in Taiwan need the TOCFL, but most apps teach Simplified Chinese and give little speaking practice. Tiantian Chinese teaches **Traditional Chinese as used in Taiwan**, follows the official TOCFL word lists, and uses AI to let learners write, speak and practise with instant feedback.

The app is written in **Python (Reflex)**, works on computers and phones, and can be installed like a mobile app. The interface comes in five languages (Vietnamese, English, Indonesian, Thai, Filipino).

| Part | What the learner can do |
|---|---|
| 學 Learn | 112 lessons from Pre-A1 to C2, with vocabulary, dialogues, grammar, exercises and audio |
| 典 Dictionary | Look up 15,462 TOCFL words and 102,264 dictionary entries by typing, speaking, **handwriting** or **taking a photo**; whole sentences are translated |
| 樹 Plant a tree | Review words every day with spaced repetition while a plum tree grows |
| 師 AI tutor | Chat freely with an AI teacher by text or voice, fix pronunciation and tones, get essays corrected |
| 考 Mock test | Official TOCFL sample tests (Bands A, B, C) with timer, scoring and explanations, plus AI-written practice tests |
| Account | Sign in with Google or email and keep progress on every device |

---

## 2. How AI is used

1. **My own deep learning model.** I trained a CNN that recognises **1,403 handwritten Traditional Chinese characters**. On test images it is right **94.9%** of the time on the first guess and **98.9%** within five suggestions. It powers handwriting lookup in the dictionary and runs inside the app without a GPU. Training notebook: [`dli/handwriting_cnn.ipynb`](dli/handwriting_cnn.ipynb).
2. **Generative AI (Google Gemini).** The AI tutor, sentence translation, reading text from photos, essay correction, study plans and new practice tests.
3. **Speech AI.** Speech recognition and text-to-speech in the browser, used for voice chat and pronunciation scoring by tone.
4. **Learning from users.** Learners can choose to share their handwriting and pronunciation results (off by default, no audio stored), so the model can be retrained on real data later.

![Training curves of the handwriting CNN](evidence/14_cnn_training_curves.png)

---

## 3. Relevance to the course

The course content is NVIDIA DLI *Fundamentals of Deep Learning* (深度學習基礎理論與實踐). This project applies it directly.

| Course topic | In this project |
|---|---|
| Image classification (MNIST lab) | Handwritten character recognition, 1,403 classes instead of 10 |
| Convolutional neural networks | CNN with convolution, batch normalisation and pooling layers |
| Data augmentation | Rotation, scaling, shifting and erasing during training |
| Train, validation and test sets | 80/10/10 split, final accuracy measured once on the test set |
| Deploying a model | The trained model runs in the web app for real users |
| Pretrained models | Gemini, speech recognition and speech synthesis used as ready-made AI services |

---

## 4. How to run

**On GitHub Codespaces (easiest)**
1. Click **Code › Codespaces › Create codespace**.
2. Add your Gemini key as a Codespaces secret named `GEMINI_API_KEY`, or put `GEMINI_API_KEY=...` in a `.env` file.
3. In the terminal run
   ```bash
   pip install -r requirements.txt
   reflex run
   ```
4. Open port **3000**.

**On your own computer**
```bash
pip install -r requirements.txt
cp .env.example .env    # add your GEMINI_API_KEY
reflex run              # open http://localhost:3000
```

Without a key, lessons, the dictionary (including handwriting), Plant a tree and the official mock tests still work. Run the automated tests with `pip install pytest && pytest -q` (20 tests).

---

## 5. Evidence

| | |
|---|---|
| ![Lesson](evidence/03_lesson_vocabulary.png) Lesson vocabulary with audio | ![Paragraph lookup](evidence/04_dictionary_paragraph.png) Paragraph split into words with pinyin and meanings |
| ![Sentence lookup](evidence/04b_dictionary_sentence_lookup.png) Sentence translated into Traditional Chinese | ![Handwriting lookup](evidence/04c_handwriting_cnn_lookup.png) Handwriting lookup with the trained CNN |
| ![Plant a tree](evidence/05_garden_spaced_repetition.png) Daily review with spaced repetition | ![Voice chat](evidence/06_tutor_live_voice_chat.png) Voice conversation with the AI tutor |
| ![Tones](evidence/07_tutor_pronunciation_tones.png) Pronunciation and tone feedback | ![Mock test](evidence/08_mock_test_band_b.png) Official Band B sample test |
| ![Account](evidence/09_account_sync.png) Progress synced after sign-in | ![Mobile](evidence/10_mobile_home.png) Phone view |

- Demo video: [evidence/demo.mp4](evidence/demo.mp4)
- Test results: [evidence/12_test_results.txt](evidence/12_test_results.txt) (20 of 20 passed)
- Model mistakes on test images: [evidence/15_cnn_test_mistakes.png](evidence/15_cnn_test_mistakes.png)

Screenshots 04b, 06 and 07 were taken in test mode with simulated voice input and sample AI replies.

---

## 6. Data sources

- Vocabulary: **TBCL 華語文能力基準詞表**, National Academy for Educational Research (國家教育研究院)
- Dictionary: **CC-CEDICT** (CC BY-SA 4.0)
- Mock tests: official TOCFL sample tests by **SC-TOP (國家華語測驗推動工作委員會)**, for practice only
- Handwriting model: **Traditional Chinese Handwriting Dataset** by AI-FREE Team (CC BY-NC-SA 4.0), 73,366 images
- Vietnamese meanings and translations: generated with Gemini, checked against Unicode Unihan

---

## 7. Source code

```
tt/        the app (pages, AI tutor, dictionary, tests, handwriting model)
dli/       CNN training notebook and model files
tools/     data preparation scripts
tests/     automated tests
evidence/  screenshots, video and test results
slides/    proposal slides
```

---

## 8. Reflection

- **Training my own model** taught me the most. The first epochs were almost random, and data augmentation, batch normalisation and a better learning-rate schedule raised accuracy to 94.9% on a normal laptop CPU.
- **Fair pronunciation scoring.** Speech recognition often writes a correct sound as a different character, so I compare pinyin and tones instead of characters.
- **Keeping AI safe and affordable.** API keys stay on the server, and each user has a daily AI limit.
- **Use of AI tools.** I used Claude to help write code and process data. The idea, feature choices, data sources and testing were my own work.

This repository contains **no passwords, API keys or tokens**.
