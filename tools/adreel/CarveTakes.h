// Ad F ("carve/"): a song through ArtFreq FX. Included by AdReel.cpp inside its unnamed namespace, after HeroTakes.h.
//
//   --takes f-carve --song <wav> --pic <png,png,...> --mode carve,carveDraw,... --fx start,end,lowHz,highHz,density,length choice,depth,contrast
//           --at <beat,beat,...>
//                      the song from its first sample; picture k goes on the canvas for the passes from beat k on, in mode k
//                      ("-" for no picture). f-carve.wav is what comes out, with the plug-in's latency taken off: sample for
//                      sample on the song's clock. f-carve-input.wav is the song.
//   --takes f-ui       ArtFreq FX's window after it has heard one pass of the song, as a PNG at --scale, and its parts
//
// SPDX-License-Identifier: AGPL-3.0-or-later

#pragma once

struct CarvePlan
{
    juce::File song;
    juce::Array<juce::File> pictures;
    juce::StringArray modes;
    juce::Array<double> beats;
    float start = 0.0f, end = 1.0f, lowHz = 300.0f, highHz = 12000.0f, density = 512.0f, lengthChoice = 3.0f, depth = -80.0f, contrast = -1.0f, level = -1000.0f;
    juce::String name { "f-carve" };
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
    setParameter (p, params::id::depth, carvePlan.depth);

    if (carvePlan.contrast >= 0.0f)
        setParameter (p, params::id::contrast, carvePlan.contrast);

    if (carvePlan.level > -1000.0f)
        setParameter (p, params::id::level, carvePlan.level);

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
