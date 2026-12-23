// Ad F ("carve/"): a song through ArtFreq FX. Included by AdReel.cpp inside its unnamed namespace, after HeroTakes.h.
//
//   --takes f-carve --song <wav> --pic <png,png,...> --mode carve,carveDraw,... --fx start,end,lowHz,highHz,density,length choice,depth,contrast
//           --at <beat,beat,...>
//                      the song from its first sample; picture k goes on the canvas for the passes from beat k on, in mode k
//                      ("-" for no picture). f-carve.wav is what comes out, with the plug-in's latency taken off: sample for
//                      sample on the song's clock. f-carve-input.wav is the song.
//   --takes f-ui --song <wav> --pic <png>
//                      ArtFreq FX's window at rest after it has heard one pass of the song, as PNGs at --scale, and its parts:
//                      f-ui-song (nothing drawn), -carve, -carveDraw, -grid (an empty canvas)
//   --takes f-type --song <wav> --pic <png> --text <words, | for a new line> --words <lowHz,highHz,level,density>
//                      ArtFreq FX's window filmed while the song runs through it in Carve + Draw: the picture from beat 32,
//                      "+ Text" on beat 42 and the words typed in sixteenths, the drawer closed, the words' own passes from beat 48
//                      on. Nothing is added to the window. f-type.mkv from picture 540 of the ad on, f-type-song.wav on the song's clock
//   --takes f-words --text <line|line|...> --font <0..> --words <lowHz,highHz,level,density>
//                      captions made with ArtFreq: each line typed as a text of its own that fills the canvas, and the canvas as it
//                      then shows the real sound: f-words-<k>.png (the canvas alone), at --scale
//   --takes f-main --pic <png> --curve <txt>
//                      ArtFreq's own window: f-line-window (the painted line), f-face-window, f-grid-window, and one pass of
//                      each as WAV (the pass starts two pictures in)
//
// SPDX-License-Identifier: AGPL-3.0-or-later

#pragma once

struct CarvePlan
{
    juce::File song;
    juce::Array<juce::File> pictures;
    juce::StringArray modes;
    juce::Array<double> beats;
    float start = 0.0f, end = 1.0f, lowHz = 300.0f, highHz = 12000.0f, density = 512.0f, lengthChoice = 3.0f, depth = -80.0f, contrast = -1.0f, level = -1000.0f,
          rangeLow = 100.0f, rangeHigh = 20000.0f;
    juce::File curve;                // the painted line: "x y" per row, 0..1 of the canvas, y from the bottom
    juce::String name { "f-carve" };
    juce::String text { "YOUR NAME|HERE" };
    int font = 0;
    float textLow = 160.0f, textHigh = 14000.0f, textStart = 0.03f, textEnd = 0.97f, textLevel = -4.5f, textDensity = 160.0f;
};
CarvePlan carvePlan;

EffectMode effectModeNamed (const juce::String& s)
{
    return s == "carveDraw" ? EffectMode::carveDraw : s == "stencil" ? EffectMode::stencil : s == "draw" ? EffectMode::draw : EffectMode::carve;
}

Stereo readSong (const juce::File& file)
{
    juce::AudioFormatManager formats;
    formats.registerBasicFormats();
    std::unique_ptr<juce::AudioFormatReader> reader (formats.createReaderFor (file));
    Stereo song;

    if (reader == nullptr || reader->sampleRate != sampleRate)
    {
        check (false, "read " + file.getFileName() + " (48 kHz WAV)");
        return song;
    }

    juce::AudioBuffer<float> buffer (2, static_cast<int> (reader->lengthInSamples));
    reader->read (&buffer, 0, buffer.getNumSamples(), 0, true, true);

    for (size_t channel = 0; channel < 2; ++channel)
        song[channel].assign (buffer.getReadPointer (static_cast<int> (channel)), buffer.getReadPointer (static_cast<int> (channel)) + buffer.getNumSamples());

    return song;
}

void configureCarve (ArtFreqProcessor& p)
{
    setParameter (p, params::id::length, carvePlan.lengthChoice);
    setParameter (p, params::id::repeat, 1.0f);
    setParameter (p, params::id::density, carvePlan.density);

    if (p.isEffect())
        setParameter (p, params::id::depth, carvePlan.depth);


    if (carvePlan.contrast >= 0.0f)
        setParameter (p, params::id::contrast, carvePlan.contrast);

    if (carvePlan.level > -1000.0f)
        setParameter (p, params::id::level, carvePlan.level);

    setParameter (p, params::id::rangeLow, carvePlan.rangeLow);
    setParameter (p, params::id::rangeHigh, carvePlan.rangeHigh);
    setParameter (p, params::id::lowEnd, 1.0f);   // Stripes: every line at its own place, also in the lows
    setView (p, -20.0f);
}

ArtDocument carveDrawing (const juce::File& file)
{
    if (! file.existsAsFile())
        return {};

    return pictureDrawing (file, carvePlan.start, carvePlan.end, carvePlan.lowHz, carvePlan.highHz);
}

void filmCarve (const juce::File& outputDir)
{
    Take take (carvePlan.name, true, configureCarve, outputDir, ArtDocument {});
    take.writeMain = false;
    take.bpm = heroBpm;
    take.input = readSong (carvePlan.song);

    // Its output is its latency behind its input: the DAW starts so that the song's first sample leaves on a picture.
    const auto latency = take.processor->getLatencySamples();
    const auto lead = (latency + samplesPerFrame - 1) / samplesPerFrame;
    take.pressPlay (lead * samplesPerFrame - latency);
    take.advance (lead);
    const auto pictures = static_cast<int> (take.input[0].size()) / samplesPerFrame;

    for (int k = 0; k <= carvePlan.pictures.size(); ++k)
    {
        // The drawing goes in two pictures before its pass, so that its plan is ready when the pass starts.
        const auto until = k < carvePlan.beats.size() ? static_cast<int> (std::floor (carvePlan.beats[k] * 60.0 / heroBpm * framesPerSecond)) - 2 : pictures;

        while (take.frames < lead + juce::jmin (until, pictures))
            take.advance (1);

        if (k < carvePlan.pictures.size())
        {
            setParameter (*take.processor, params::id::mode, static_cast<float> (static_cast<int> (effectModeNamed (carvePlan.modes[juce::jmin (k, carvePlan.modes.size() - 1)]))));
            take.processor->setDocument (carveDrawing (carvePlan.pictures[k]));
            take.processor->rebuildPlanIfNeeded();
        }
    }

    for (auto& channel : take.output)   // off with the lead: the file is on the song's clock
        channel.erase (channel.begin(), channel.begin() + lead * samplesPerFrame);

    check (writeWav (take.output, outputDir.getChildFile (carvePlan.name + "-song.wav")), "write the carved song");

    for (auto& channel : take.output)
        channel.insert (channel.begin(), static_cast<size_t> (lead * samplesPerFrame), 0.0f);
}

/** ArtFreq FX's window with the song it has just heard. */
void filmCarveWindow (const juce::File& outputDir)
{
    Take take ("f-ui", true, configureCarve, outputDir, ArtDocument {});
    take.writeMain = false;
    take.bpm = heroBpm;
    take.input = readSong (carvePlan.song);

    // On the (virtual) screen: only then does the plug-in keep the song it hears for its canvas.
    take.editor->setTopLeftPosition (0, 0);
    take.editor->addToDesktop (0);
    take.editor->setVisible (true);
    juce::Desktop::setMousePosition ({ 4000, 4000 });
    pump (200);
    take.editor->createComponentSnapshot (take.editor->getLocalBounds(), true, 1.0f);
    pump (2500);                                      // open for a moment: from then on the plug-in keeps the song it hears, and shows no stand-in

    const auto pass = juce::roundToInt (std::ceil (8.5 * 60.0 / heroBpm * framesPerSecond));
    juce::Image black (juce::Image::ARGB, 400, 400, true);   // a stencil of a speck in the top corner: an empty canvas
    black.clear (black.getBounds(), juce::Colours::black);
    ArtDocument plain;                                // carves nothing: the song as it is, and no "add text" card over it
    plain.objects.push_back (ArtDocument::makeImageObject (prepareImportedImage (black), carvePlan.rangeLow, carvePlan.rangeHigh));
    plain.objects.back().imageMode = ImageMode::original;
    plain.objects.back().startTime = 0.0f;
    plain.objects.back().endTime = 1.0f;
    black.setPixelAt (200, 0, juce::Colour (0xff202020));
    ArtDocument nothing;
    nothing.objects.push_back (ArtDocument::makeImageObject (prepareImportedImage (black), carvePlan.rangeLow, carvePlan.rangeHigh));
    nothing.objects.back().imageMode = ImageMode::original;
    nothing.objects.back().startTime = 0.0f;
    nothing.objects.back().endTime = 1.0f;
    take.pressPlay (0);
    take.advance (pass);                              // one pass, so that the canvas has the song
    take.playStart = -1;
    take.advance (4);

    struct State { const char* name; EffectMode mode; const ArtDocument& drawing; };

    for (const auto& state : { State { "song", EffectMode::carve, plain }, State { "carve", EffectMode::carve, carveDrawing (carvePlan.pictures[0]) },
                               State { "carveDraw", EffectMode::carveDraw, carveDrawing (carvePlan.pictures[0]) }, State { "grid", EffectMode::stencil, nothing } })
    {
        setParameter (*take.processor, params::id::mode, static_cast<float> (static_cast<int> (state.mode)));
        take.processor->setDocument (state.drawing);
        take.processor->rebuildPlanIfNeeded();
        take.pressPlay (0);
        take.advance (pass);
        take.playStart = -1;                          // the DAW stops
        take.advance (4);
        take.editor->selectObject (juce::Uuid::null());
        pump (300);
        take.settle();
        saveWindow (take, state.name);
    }
}

/** The words typed into the song, as a user does it, while the song plays. */
void filmCarveTyping (const juce::File& outputDir)
{
    Take take ("f-type", true, configureCarve, outputDir, ArtDocument {});
    take.writeMain = false;
    take.bpm = heroBpm;
    take.input = readSong (carvePlan.song);
    take.editor->setTopLeftPosition (0, 0);           // on the (virtual) screen: only then does the plug-in keep the song it hears
    take.editor->addToDesktop (0);
    take.editor->setVisible (true);
    juce::Desktop::setMousePosition ({ 4000, 4000 });
    pump (200);
    take.editor->createComponentSnapshot (take.editor->getLocalBounds(), true, shotScale);
    pump (2500);                                      // open for a moment: from then on the plug-in keeps the song it hears

    const auto latency = take.processor->getLatencySamples();
    const auto lead = (latency + samplesPerFrame - 1) / samplesPerFrame;
    take.pressPlay (lead * samplesPerFrame - latency);
    take.advance (lead);
    const auto at = [lead] (double beat) { return lead + static_cast<int> (std::floor (beat * 60.0 / heroBpm * framesPerSecond)); };
    // A moment after a change the canvas has measured the real output ("Your track"). It does so by itself, but by the clock on
    // the wall, and a picture takes longer to film than to play: here it is done when that moment has passed in the film.
    constexpr int moment = 9;
    int changed = 0, passes = 0;
    take.beforePicture = [&]
    {
        if (const auto pass = static_cast<int> ((take.frames - lead) / (8.0 * 60.0 / heroBpm * framesPerSecond)); pass != passes)
        {
            passes = pass;
            changed = take.frames;
        }

        if (take.writeMain && take.frames - changed >= moment && ! take.canvas->getPreviewStatus().current)
            take.settle();
    };
    const auto until = [&take] (int frame) { while (take.frames < frame) take.writeMain ? take.film() : take.advance (1); };
    const auto mode = [&take] (EffectMode m) { setParameter (*take.processor, params::id::mode, static_cast<float> (static_cast<int> (m))); };

    // The canvas shows the drawing in the song's last pass, and there is a pass only with something drawn: a black picture, which carves nothing.
    until (at (24) - 2);
    juce::Image black (juce::Image::ARGB, 400, 400, true);
    black.clear (black.getBounds(), juce::Colours::black);
    ArtDocument plain;
    plain.objects.push_back (ArtDocument::makeImageObject (prepareImportedImage (black), carvePlan.rangeLow, carvePlan.rangeHigh));
    plain.objects.back().imageMode = ImageMode::original;
    plain.objects.back().startTime = 0.0f;
    plain.objects.back().endTime = 1.0f;
    take.processor->setDocument (plain);
    take.processor->rebuildPlanIfNeeded();
    until (at (32) - 2);
    mode (EffectMode::carveDraw);
    take.processor->setDocument (carveDrawing (carvePlan.pictures[0]));
    take.processor->rebuildPlanIfNeeded();
    until (lead + 538);
    take.editor->selectObject (juce::Uuid::null());
    pump (300);
    take.settle();
    until (lead + 540);
    take.writeMain = true;
    take.mark ("ad540");
    until (at (42));

    // "+ Text": the text box as the button makes it (the word "Text"), as large as the words will be
    ArtDocument words;
    words.objects.push_back (makeWord ("Text", carvePlan.textLow, carvePlan.textHigh, carvePlan.textStart, carvePlan.textEnd));
    words.objects.back().fontIndex = carvePlan.font;
    const auto id = words.objects.back().id;
    setParameter (*take.processor, params::id::level, carvePlan.textLevel);
    setParameter (*take.processor, params::id::density, carvePlan.textDensity);
    take.processor->setDocument (words);
    take.editor->selectObject (id);
    changed = take.frames;
    pump (60);
    take.noteRects ("typing/");
    take.mark ("added");
    until (at (42.75));

    if (auto* field = findPart<juce::TextEditor> (*take.editor, "inspector-text"))
    {
        field->selectAll();
        take.mark ("typing");

        auto beat = 42.75;

        for (const auto letter : carvePlan.text.replaceCharacter ('|', '\n'))
        {
            until (at (beat));
            field->insertTextAtCaret (juce::String::charToString (letter));
            changed = take.frames;
            pump (30);
            beat += 0.25;
        }

        until (at (beat));
    }

    take.mark ("typed");
    until (at (47));
    take.editor->selectObject (juce::Uuid::null());   // Esc: the drawer closes
    changed = take.frames;
    pump (400);
    take.mark ("closed");
    take.noteRects ("closed/");
    until (static_cast<int> (take.input[0].size()) / samplesPerFrame);

    auto song = take.output;

    for (auto& channel : song)
        channel.erase (channel.begin(), channel.begin() + lead * samplesPerFrame);

    check (writeWav (song, outputDir.getChildFile ("f-type-song.wav")), "write the song with the words");
}

void filmCaptions (const juce::File& outputDir)
{
    const auto lines = juce::StringArray::fromTokens (carvePlan.text, "|", {});

    for (int k = 0; k < lines.size(); ++k)
    {
        ArtDocument words;
        words.objects.push_back (makeWord (lines[k], carvePlan.textLow, carvePlan.textHigh, 0.01f, 0.99f));
        words.objects.back().fontIndex = carvePlan.font;
        Take take ("f-words", false, [] (ArtFreqProcessor& p)
        {
            setParameter (p, params::id::length, 5.0f);      // 8 bars: long enough for sharp edges in time
            setParameter (p, params::id::density, carvePlan.textDensity);
            setParameter (p, params::id::lowEnd, 1.0f);
            setParameter (p, params::id::rangeLow, carvePlan.textLow);
            setParameter (p, params::id::rangeHigh, carvePlan.textHigh);
            setView (p, -20.0f);
        }, outputDir, words);
        take.writeMain = false;
        take.advance (2);
        take.editor->selectObject (juce::Uuid::null());
        take.settle();
        savePng (take.editor->createComponentSnapshot (take.editor->getLocalArea (take.canvas, take.canvas->getDrawingArea().toNearestInt()), true, shotScale),
                 outputDir.getChildFile ("f-words-" + juce::String (k) + ".png"));
    }
}

void configureCarveMain (ArtFreqProcessor& p)
{
    configureCarve (p);
    setParameter (p, params::id::repeat, 0.0f);
    setView (p, -14.0f);
}

void filmMainWindow (const juce::File& outputDir)
{
    ArtDocument line;
    juce::Array<juce::Point<float>> points;

    for (const auto& row : juce::StringArray::fromLines (carvePlan.curve.loadFileAsString()))
        if (const auto xy = juce::StringArray::fromTokens (row, " ", {}); xy.size() >= 2)
        {   // the paint layer always runs from 20 Hz to 20 kHz, whatever the canvas shows
            const auto hz = carvePlan.rangeLow * std::pow (carvePlan.rangeHigh / carvePlan.rangeLow, xy[1].getFloatValue());
            points.add ({ xy[0].getFloatValue() * ArtDocument::paintWidth, (1.0f - std::log10 (hz / 20.0f) / 3.0f) * ArtDocument::paintHeight });
        }

    check (points.size() > 1, "read the line");
    BrushStroke stroke;
    stroke.radiusY = 3.0f;
    stroke.radiusX = 3.6f;
    stroke.softness = 0.5f;

    for (int i = 1; i < points.size(); ++i)
    {
        stroke.from = points[i - 1];
        stroke.to = points[i];
        line.paintStroke (stroke);
    }

    const auto face = carveDrawing (carvePlan.pictures[0]);
    auto grid = face;
    grid.objects.back().visible = false;

    struct State { const char* name; const ArtDocument& drawing; float density; bool brush; };

    for (const auto& state : { State { "f-line", line, 512.0f, true }, State { "f-face", face, carvePlan.density, false }, State { "f-grid", grid, carvePlan.density, false } })
    {
        Take take (state.name, false, configureCarveMain, outputDir, state.drawing);
        take.writeMain = false;
        take.bpm = heroBpm;
        setParameter (*take.processor, params::id::density, state.density);
        take.advance (2);   // the host's tempo arrives with its first block
        take.editor->selectObject (juce::Uuid::null());

        if (state.brush)
            take.content->keyPressed (juce::KeyPress ('b', juce::ModifierKeys(), 'b'));

        take.settle();
        saveWindow (take, "window");
        take.pressPlay();                       // and one pass of it, as it sounds
        take.advance (juce::roundToInt (std::ceil (9.0 * 60.0 / heroBpm * framesPerSecond)));
    }
}
