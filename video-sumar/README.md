# Transcript și sumar video

Aplicație locală pentru uz personal. Primește un link de YouTube sau Instagram și produce transcriptul și sumarul clipului.

## Instalare

Necesită Python 3.10 sau mai nou.

```bash
cd video-sumar
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env           # completează cheile
python app.py
```

Interfața se deschide la http://127.0.0.1:8765.

## Chei

| Variabilă | Când e necesară |
|---|---|
| `ANTHROPIC_API_KEY` | Pentru sumar. Se creează la https://platform.claude.com. Alternativ, `ant auth login` ([instalare CLI](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart)) |
| `GROQ_API_KEY` sau `OPENAI_API_KEY` | Pentru Instagram și pentru clipurile YouTube fără subtitrare. API-ul Claude nu primește audio |

Dacă ambele chei de transcriere sunt completate, se folosește Groq.

## Cum funcționează

1. yt-dlp citește datele clipului.
2. Dacă există subtitrare YouTube, aceasta devine transcriptul.
3. Altfel, sunetul este descărcat, împărțit în bucăți de 20 de minute și trimis la Groq sau OpenAI.
4. Claude generează sumarul din transcript, titlu și descriere.
5. Rezultatul este salvat ca Markdown în `rezultate/`.

Serverul acceptă conexiuni doar de pe calculatorul tău. Transcriptul ajunge la Anthropic, iar sunetul la Groq sau OpenAI.

## Probleme frecvente

- Instagram cere adesea autentificare. Alege în interfață browserul în care ești logat. Pe macOS, Safari cere acces complet la disc pentru terminal.
- Dacă descărcarea nu mai merge după o schimbare a platformei, actualizează yt-dlp cu `pip install -U "yt-dlp[default,deno]"`.
