# 天天華語 Tiantian Chinese

**An AI-powered web app for learning Traditional Chinese and preparing for the TOCFL**

| Item | Details |
|---|---|
| Course | **BA5077 AIoT產品發展實作** (AIoT Product Development) |
| Student ID | **115481603** |
| Name | **Le Thi Thuy Duong** (黎氏垂楊), PhD program, Department of Business Administration, National Central University |
| Instructor | **劉書銘 (Prof. Samuel Liu)** |
| Assignment | Individual project, academic year 115, semester 1 |
| Proposal slides | [slides/Tiantian_Chinese_Proposal_2026-11.pptx](slides/Tiantian_Chinese_Proposal_2026-11.pptx) (presented in class on November 10) |

![Tiantian Chinese home page](evidence/02_home.png)

---

## 1. Project description

### The problem
International students and workers in Taiwan need to pass the TOCFL (Test of Chinese as a Foreign Language). Most learning tools teach Simplified Chinese with Mainland usage, and few of them let learners actually speak and get instant feedback. As a Vietnamese PhD student at NCU, I faced this problem myself.

### The solution
Tiantian Chinese is a full-stack web app written in Python with [Reflex](https://reflex.dev). It can be installed on a phone like a native app (PWA) and combines generative AI (Google Gemini) with in-browser speech recognition and speech synthesis.

| Module | What it does | Role of AI |
|---|---|---|
| 學 Lessons | 112 lessons across the seven TOCFL levels (Pre-A1 to C2), each with vocabulary, dialogue, reading, grammar and practice | Native-speed audio for every word and example sentence (speech synthesis) |
| 典 Dictionary | 15,462 TOCFL/TBCL words plus 102,264 CC-CEDICT entries; look up a word, a sentence or a whole paragraph by **typing, speaking, handwriting or taking a photo** | **Handwriting recognition with a CNN I trained myself** (section 3), word segmentation, **sentence translation in both directions** (Chinese ↔ the learner's language), voice input, and **reading text from photos** with Gemini vision |
| 樹 Plant a tree | Daily spaced-repetition study; a plum tree grows from seed to blossom and fruit | AI coach with daily advice, adaptive placement test, AI-generated 7-day study plan |
| 師 AI tutor | Three tools: **Chat with the tutor** (free conversation on any topic the learner chooses, by text or by voice, like the Gemini app), **Fix pronunciation**, **Improve writing** | **Live voice conversation** (listen, think, speak in a hands-free loop), character-by-character pronunciation feedback, TOCFL-style essay grading with corrections |
| 考 Mock test | Official sample papers for Bands A, B and C, plus new AI-written papers in the real format; timed, scored, explained | Gemini **generates new papers** and **explains each answer** |
| Account | Sign in with Google or an email link, progress synced across devices, self-service account deletion | — |

The interface is available in five languages: Vietnamese, English, Indonesian, Thai and Filipino.

---

## 2. AI relevance

1. **LLM application development.** Every AI feature calls Gemini from the server, with **system prompts** that set the role and the learner's level, and **structured JSON output** that the code validates before display (`tt/ai.py`, `tt/tutor.py`).
2. **A deep learning model trained in this project.** A convolutional neural network recognises handwritten Traditional Chinese characters (94.9% top-1, 98.9% top-5 on 1,403 characters). It runs inside the app on the server CPU with NumPy. See section 3.
3. **Multimodal AI.** Photo lookup in the dictionary sends a picture to Gemini's vision model, which reads the Traditional Chinese text (menus, signs, labels) and translates it; the text is then segmented into words with pinyin and meanings.
4. **Voice AI pipeline.** Speech recognition (ASR) → LLM reply → speech synthesis (TTS) → listen again, forming a hands-free conversation loop.
5. **Quality control of AI output.** Pronunciation scoring does not rely on the LLM alone. I designed an alignment algorithm based on pinyin syllables and tones (`pron_score` in `tt/data.py`) that compares what the recognizer heard with the target sentence and labels each character as correct, wrong tone, or wrong/missing sound. Homophones are handled correctly.
6. **Responsible AI use.** API keys live only in server environment variables; there are per-user and site-wide daily AI limits to prevent abuse and runaway costs; the privacy policy explains what is sent to the AI.

---

## 3. Deep learning model trained in this project (NVIDIA DLI)

To apply the *Fundamentals of Deep Learning* course directly, I trained my own CNN for **handwritten character recognition**, the model behind **Dictionary → Handwriting**. The full workflow is in the notebook [`dli/handwriting_cnn.ipynb`](dli/handwriting_cnn.ipynb), executed with all outputs.

| Step | Details |
|---|---|
| Data | [Traditional Chinese Handwriting Dataset](https://github.com/AI-FREE-Team/Traditional-Chinese-Handwriting-Dataset) (AI-FREE Team, CC BY-NC-SA 4.0). I kept the **1,403 characters used in the app from Pre-A1 to B1**: **73,366 images**, about 52 per character |
| Preprocessing | Crop to the ink, centre in a square, resize to 32×32. The same function (`dli/hwdata.py`, `tt/hwr.py`) is applied to what learners draw in the app |
| Split | Stratified 80 / 10 / 10 per character: 58,116 train, 7,317 validation, 7,933 test |
| Augmentation | Random rotation ±12°, scaling, shifting, stroke thickening, random erasing (as in the DLI augmentation lab) |
| Model | 5 convolution blocks (Conv → BatchNorm → ReLU), max pooling, global average pooling, dropout, fully connected output with 1,403 classes; 896,603 parameters |
| Training | AdamW, one-cycle learning rate, label smoothing 0.1, batch 128, 16 epochs on CPU (about 16 minutes) |
| **Result on the test set** | **Top-1 accuracy 94.9%, top-5 accuracy 98.9%** (chance = 0.07%) |
| Deployment | BatchNorm folded into the convolutions, weights exported as float16 (1.6 MB) and run with **NumPy only** in `tt/hwr.py`; NumPy and PyTorch give the same prediction on 300/300 test images |

![Training curves](evidence/14_cnn_training_curves.png)

Most errors are look-alike characters, for example 風→鳳, 免↔兔, 兩→雨, 容→客. This is why the app shows **six candidates** instead of one: the right character is in the top five 98.9% of the time.

![Test mistakes](evidence/15_cnn_test_mistakes.png)

### Learning from users over time
Accounts have an **opt-in** setting, "Help improve the AI" (off by default). When it is on, the app stores:
- each handwritten character as a small 32×32 image, **labelled by the learner** when they pick the right candidate, together with the model's own top-1 guess at that moment (so model mistakes are recorded too);
- pronunciation results (target sentence, what was recognised, per-character score), **without audio**.

Data goes to the `contrib` table in Supabase with row-level security; deleting the account deletes it. `tools/export_contrib.py` exports the samples into class folders, and the notebook can be re-run on the original data plus these real learner drawings to **fine-tune the model** on finger-written input.

### Next model in the same style
A CNN on spectrograms that classifies the **four Mandarin tones**, using the Tone Perfect dataset (Michigan State University, 9,840 recordings of all 410 syllables in four tones) plus the pronunciation data collected above, to score tones directly from audio.

---

## 4. Relevance to the course

The AIoT course is built on NVIDIA DLI **Fundamentals of Deep Learning** (深度學習基礎理論與實踐) and applies deep learning to real products and devices. The project connects to the course content as follows.

| Course topic | How it appears in this project |
|---|---|
| Image classification (MNIST lab) | Handwritten character classification with 1,403 classes instead of 10, trained in `dli/handwriting_cnn.ipynb` |
| Convolutional neural networks (ASL lab) | Conv → BatchNorm → ReLU → MaxPool blocks with global average pooling, 896,603 parameters |
| Data augmentation | Rotation, scaling, shifting, stroke thickening and random erasing applied on the fly to every batch |
| Training, validation and test sets | Stratified 80/10/10 split; best epoch chosen on validation; test set used once (94.9% top-1, 98.9% top-5) |
| Deploying a trained model | Weights exported and run in the web app with NumPy; predictions checked against PyTorch |
| Pretrained models and transfer learning | Large pretrained models (Gemini, speech recognition, speech synthesis) adapted to the "Chinese teacher" task through prompting |
| Sequence data and NLP | Chinese word segmentation, pinyin syllable splitting, Transformer language models for dialogue and translation |
| Continuous improvement | Opt-in collection of learner-labelled handwriting and pronunciation data to fine-tune the models |
---

## 5. Requirements and how to run

### Requirements
- Python 3.10 or later (Reflex installs the Node.js front-end packages automatically)
- A Google Gemini API key for the AI features (free at https://aistudio.google.com/apikey)
- Chrome or Edge for speech recognition

### Easiest: GitHub Codespaces
1. In this repository click **Code › Codespaces › Create codespace**.
2. Add `GEMINI_API_KEY` under GitHub **Settings › Codespaces › Secrets** and allow this repository to use it.
3. In the terminal run
   ```bash
   pip install -r requirements.txt
   bash run.sh
   ```
4. When `App running at` appears, click **Open in Browser** (port 3000).

### Run locally
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env      # put your GEMINI_API_KEY in .env
bash run.sh               # open http://localhost:3000
```

**If Google rejects the Gemini key** (some new `AQ.` keys currently fail with `ACCESS_TOKEN_TYPE_UNSUPPORTED`), the app automatically falls back to **GitHub Models** (`openai/gpt-4.1-mini`) using the `GITHUB_TOKEN` that Codespaces provides, or a `GITHUB_MODELS_TOKEN` with the *Models: read* permission. Set `AI_PROVIDER=gemini` or `AI_PROVIDER=github` to force one provider.

Without an API key, lessons, the dictionary, Plant a tree, the official sample tests and pronunciation scoring still work; only the AI features show a notice.

### Retrain the handwriting model (optional)
```bash
pip install torch matplotlib nbclient ipykernel
git clone https://github.com/AI-FREE-Team/Traditional-Chinese-Handwriting-Dataset
# unzip the four files in Traditional-Chinese-Handwriting-Dataset/data
cd dli && HW_DIR="../Traditional-Chinese-Handwriting-Dataset/data/cleaned_data(50_50)" jupyter nbconvert --to notebook --execute --inplace handwriting_cnn.ipynb
cp hanzi_cnn.npz hanzi_labels.json ../tt/data/
```
The app itself only needs NumPy; PyTorch is needed only for training.

### Automated tests
```bash
pip install pytest && pytest -q
```

Account sync (Supabase) and production deployment (Render / Docker) are described in [docs/README_vi.md](docs/README_vi.md).

---

## 6. Evidence

All screenshots are in the [`evidence/`](evidence/) folder.

| | |
|---|---|
| ![Lesson vocabulary](evidence/03_lesson_vocabulary.png) Lesson vocabulary with pinyin, meanings, example sentences and audio for each word and sentence | ![Paragraph analysis](evidence/04_dictionary_paragraph.png) Paste a paragraph to segment it into words with pinyin and meanings |
| ![Sentence lookup](evidence/04b_dictionary_sentence_lookup.png) Look up a sentence in your own language: AI translates it into Traditional Chinese with pinyin and word breakdown | ![Handwriting lookup](evidence/04c_handwriting_cnn_lookup.png) Handwriting lookup: the trained CNN suggests six characters |
| ![Plant a tree](evidence/05_garden_spaced_repetition.png) Spaced-repetition Plant-a-tree challenge with activity heat map | |
| ![Live voice chat](evidence/06_tutor_live_voice_chat.png) AI tutor voice mode: hands-free conversation (listening) | ![Tone practice](evidence/07_tutor_pronunciation_tones.png) Pronunciation practice: character alignment and tone curve |
| ![Official sample test](evidence/08_mock_test_band_b.png) Band B official sample test, listening section | ![Account sync](evidence/09_account_sync.png) Progress synced across devices after sign-in |
| ![Mobile home](evidence/10_mobile_home.png) Mobile view (installable as an app) | ![Mobile lesson](evidence/11_mobile_lesson.png) Mobile lesson page |

- Automated test results: [evidence/12_test_results.txt](evidence/12_test_results.txt) (all 20 tests pass, including the handwriting model)
- CNN training notebook with all outputs: [dli/handwriting_cnn.ipynb](dli/handwriting_cnn.ipynb)
- Data statistics: [evidence/13_data_stats.txt](evidence/13_data_stats.txt)
- Demo video: [evidence/demo.mp4](evidence/demo.mp4)

> Note: in screenshots 04b, 06 and 07 and the demo video, speech input is simulated by a test script and AI replies come from a test mode, to verify the interface flow and the scoring logic. In real use, speech is recognized by the browser and replies are generated by Gemini.

---

## 7. Source code structure

```
tt/tt.py           pages and PWA settings
tt/ai.py           Gemini calls, JSON parsing, usage limits
tt/tutor.py        AI tutor (chat with live voice, pronunciation, writing)
tt/hwr.py          handwriting CNN inference with NumPy
tt/data.py         vocabulary, segmentation, question generation, pinyin splitting and tone scoring
tt/state.py        shared state, sign-in and sync, dictionary (sentence, voice and photo lookup)
tt/garden.py       Plant a tree (spaced repetition, adaptive placement, AI study plan)
tt/exam.py         TOCFL mock tests
tt/cloud.py        Supabase REST calls and progress merging
tt/pages_*.py      page layouts (home, lessons, dictionary, account, legal pages)
tt/i18n*.py        five interface languages
tt/data/           vocabulary, lessons, dictionary and test data (JSON)
assets/            CSS, JavaScript (speech recognition, recording, PWA), fonts, mascot
supabase/          database table and permission SQL
tools/             data processing and AI batch tools (translation, test building, cutting test pictures from the PDFs, exporting contributed data)
dli/               CNN training notebook, preprocessing, exported model and figures
tests/             automated tests
slides/            proposal slides
evidence/          screenshots, demo video and test results
```

---

## 8. Reflection

**Problems and how I solved them**
1. **Protecting the API key.** If a public web page calls the AI from the browser, anyone can see the key. All AI calls therefore run on the Python server, the key lives only in environment variables, and there are per-user and site-wide daily limits.
2. **Inaccurate scores from speech recognition.** The recognizer often writes a correctly pronounced syllable as a different character with the same sound, so comparing text directly gave wrong scores. I convert every character to its pinyin syllable and tone first: same sound and tone counts as correct, a wrong tone counts as half. Scores became fair, and the app can tell learners exactly which tone they used instead of the right one.
3. **Turn-taking in live conversation.** If the microphone stays on while the AI speaks, it hears itself. I designed a loop of "listen → think → speak, then listen again", which pauses automatically after a long silence.
4. **Sync conflicts across devices.** A phone and a laptop may learn different words. I wrote merge rules that keep the better-learned record for each word and the most recent streak, so no progress is lost.
5. **Data quality.** The source word lists had OCR typos and missing Vietnamese meanings. Automated checks found the problems, and I completed the Vietnamese meanings for every word from Pre-A1 to B1.

6. **Training my own model on a CPU.** The first epochs reached only 1–13% accuracy with 1,403 classes and about 42 images each. Data augmentation, batch normalisation, a one-cycle learning rate and label smoothing brought the model to 94.9% on unseen test images in 16 minutes without a GPU. Folding BatchNorm into the convolutions let me run the model with NumPy in the app, so the server does not need PyTorch.

**What I learned**
This project taught me both sides of applied deep learning: training and deploying my own CNN, and combining large pretrained models (language, speech, vision) into a product that people can actually use, and why prompt design, structured output, usage control and data security matter in generative AI applications.

**Use of AI tools**
I used Claude (Anthropic) to help write code, process data and debug. The product idea, feature planning, choice of data sources, and testing and acceptance were my responsibility.

---

## 9. Security and licenses

- This repository contains **no** passwords, API keys or tokens. All keys are set through environment variables or a `.env` file, which is listed in `.gitignore`.
- The handwriting model was trained on the Traditional Chinese Handwriting Dataset by the AI-FREE Team (CC BY-NC-SA 4.0, derived from STUST EECS Chinese MNIST); the app is non-commercial.
- Vocabulary follows the TBCL/TOCFL word lists; the dictionary uses CC-CEDICT (CC BY-SA 4.0); fonts LXGW WenKai TC and Be Vietnam Pro (SIL OFL); Phosphor icons (MIT).
- The official sample tests are copyright of the Steering Committee for the Test Of Proficiency-Huayu (SC-TOP, 國家華語測驗推動工作委員會) and are included for practice only. They will be removed immediately at the rights holder's request (set `TT_OFFICIAL=0` to turn them off).
