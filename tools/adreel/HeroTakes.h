// Ad E ("hero/"): the plug-in's window taken apart for the 3D scene, and pictures played by the
// instrument. Included by AdReel.cpp inside its unnamed namespace, after Take. Nothing here draws
// anything: it saves what the real editor draws, where each part of it is, and what the real
// processor plays.
//
//   --takes e-ui       the window with an empty canvas as a PNG at --scale, and parts.json: every visible component's id, type,
//                      bounds (points of the window) and on / off state
//   --takes e-density  the footer's Density knob turned from 16 to 1024 lines, one PNG per step
//   --takes e-play     every <takes>/e-pic/*.png played once by the instrument, one WAV each
//   --takes e-states   the drawing of the ad (a painted line and e-pic/hand.png) at every step of the
//                      Density knob, while the brush paints, with hand.png hidden and shown, and done
//   --takes e-emblem   ArtFreq's emblem, large, on nothing
//
// SPDX-License-Identifier: AGPL-3.0-or-later

#pragma once

void savePng (const juce::Image& image, const juce::File& file)
{
    file.deleteFile();
    juce::FileOutputStream stream (file);
    check (stream.openedOk() && juce::PNGImageFormat().writeImageToStream (image, stream), "write " + file.getFileName());
}

juce::String typeName (const juce::Component& c)
{
    if (dynamic_cast<const juce::Slider*> (&c) != nullptr)        return "slider";
    if (dynamic_cast<const juce::Button*> (&c) != nullptr)        return "button";
    if (dynamic_cast<const juce::ComboBox*> (&c) != nullptr)      return "combo";
    if (dynamic_cast<const juce::TextEditor*> (&c) != nullptr)    return "text-editor";
    if (dynamic_cast<const juce::Label*> (&c) != nullptr)         return "label";
    return "part";
}

void listParts (juce::Component& root, juce::Component& c, int depth, const juce::String& path, juce::Array<juce::var>& out)
{
    if ((depth > 0 && ! c.isVisible()) || c.getBounds().isEmpty())   // (the window itself is off screen here)
        return;

    const auto here = path + "/" + (c.getComponentID().isNotEmpty() ? c.getComponentID() : typeName (c));
    const auto b = root.getLocalArea (&c, c.getLocalBounds());
    juce::DynamicObject::Ptr one (new juce::DynamicObject());
    one->setProperty ("path", here);
    one->setProperty ("id", c.getComponentID());
    one->setProperty ("type", typeName (c));
    one->setProperty ("depth", depth);
    one->setProperty ("rect", juce::Array<juce::var> { b.getX(), b.getY(), b.getWidth(), b.getHeight() });

    if (auto* button = dynamic_cast<juce::Button*> (&c))
    {
        one->setProperty ("on", button->getToggleState());
        one->setProperty ("text", button->getButtonText());
    }

    if (auto* slider = dynamic_cast<juce::Slider*> (&c))
    {
        one->setProperty ("value", slider->getValue());
        one->setProperty ("proportion", slider->valueToProportionOfLength (slider->getValue()));
    }

    out.add (juce::var (one.get()));

    for (auto* child : c.getChildren())
        listParts (root, *child, depth + 1, here, out);
}

void saveWindow (Take& take, const juce::String& state)
{
    savePng (take.editor->createComponentSnapshot (take.editor->getLocalBounds(), true, shotScale),
             take.outputDir.getChildFile (take.name + "-" + state + ".png"));

    juce::Array<juce::var> parts;
    listParts (*take.editor, *take.editor, 0, {}, parts);
    take.outputDir.getChildFile (take.name + "-" + state + "-parts.json").replaceWithText (juce::JSON::toString (juce::var (parts)));
}

/** A picture on the canvas across `start` .. `end` of the length and `lowHz` .. `highHz`. */
ArtDocument pictureDrawing (const juce::File& file, float start, float end, float lowHz, float highHz, const juce::String& shownName = {})
{
    ArtDocument drawing;
    const auto image = juce::ImageFileFormat::loadFrom (file);
    check (image.isValid(), "load " + file.getFileName());
    auto o = ArtDocument::makeImageObject (prepareImportedImage (image), lowHz, highHz);
    o.fileName = shownName.isNotEmpty() ? shownName : file.getFileName();
    o.startTime = start;
    o.endTime = end;
    o.imageMode = ImageMode::original;
    drawing.objects.push_back (o);
    return drawing;
}

/** The picture's place, the lines, the length, and the frequencies the canvas runs between. */
struct HeroPlacement { float start = 0.0f, end = 1.0f, lowHz = 1000.0f, highHz = 20000.0f, density = 160.0f, lengthChoice = 3.0f, rangeLow = 1000.0f, rangeHigh = 20000.0f; };
HeroPlacement heroPlacement;
double heroBpm = 124.0;
juce::String heroOnly;   // --only: play just the pictures whose names start with this

void configureHero (ArtFreqProcessor& p)
{
    setParameter (p, params::id::length, heroPlacement.lengthChoice);
    setParameter (p, params::id::density, heroPlacement.density);
    setParameter (p, params::id::rangeLow, heroPlacement.rangeLow);
    setParameter (p, params::id::rangeHigh, heroPlacement.rangeHigh);
    setParameter (p, params::id::lowEnd, 1.0f);   // Stripes: every line at its own place, also in the lows
    setView (p, hookDCeiling);
}

void filmHeroUi (const juce::File& outputDir)
{
    {
        Take take ("e-ui", false, configureHero, outputDir, ArtDocument {});
        take.writeMain = false;
        take.bpm = heroBpm;
        take.settle();
        take.noteRects();
        saveWindow (take, "empty");
        take.advance (1);
    }
}

void filmHeroDensity (const juce::File& outputDir)
{
    Take take ("e-density", false, configureHero, outputDir, ArtDocument {});
    take.writeMain = false;
    const auto dir = outputDir.getChildFile ("e-density");
    dir.createDirectory();
    auto* knob = findPart<juce::Slider> (*take.editor, "density");
    auto area = take.editor->getLocalArea (knob, knob->getLocalBounds()).expanded (24, 24)
                    .getIntersection (take.editor->getLocalBounds());
    juce::Array<juce::var> steps;
    constexpr int count = 49;

    for (int i = 0; i < count; ++i)
    {
        const auto lines = std::round (16.0 * std::pow (64.0, i / static_cast<double> (count - 1)));
        knob->setValue (lines, juce::sendNotificationSync);
        pump (45);
        savePng (take.editor->createComponentSnapshot (area, true, shotScale), dir.getChildFile (juce::String (i).paddedLeft ('0', 3) + ".png"));
        juce::DynamicObject::Ptr one (new juce::DynamicObject());
        one->setProperty ("lines", lines);
        one->setProperty ("proportion", knob->valueToProportionOfLength (lines));
        steps.add (juce::var (one.get()));
    }

    juce::DynamicObject::Ptr root (new juce::DynamicObject());
    root->setProperty ("area", juce::Array<juce::var> { area.getX(), area.getY(), area.getWidth(), area.getHeight() });
    root->setProperty ("steps", steps);
    outputDir.getChildFile ("e-density-steps.json").replaceWithText (juce::JSON::toString (juce::var (root.get())));
    take.advance (1);
}

/** Every picture in e-pic/ played once, from the first sample of picture 4 of its take. */
void filmHeroPlay (const juce::File& outputDir)
{
    auto files = outputDir.getChildFile ("e-pic").findChildFiles (juce::File::findFiles, false, heroOnly + "*.png");
    files.sort();
    const auto seconds = [] { constexpr double beats[] { 1, 2, 4, 8, 16, 32 }; return beats[(int) heroPlacement.lengthChoice] * 60.0 / heroBpm; }();

    for (const auto& file : files)
    {
        Take take ("e-play-" + file.getFileNameWithoutExtension(), false, configureHero, outputDir,
                   pictureDrawing (file, heroPlacement.start, heroPlacement.end, heroPlacement.lowHz, heroPlacement.highHz));
        take.writeMain = false;
        take.bpm = heroBpm;
        take.advance (4);
        take.pressPlay();
        take.advance (juce::roundToInt (std::ceil ((seconds + 0.5) * framesPerSecond)));
    }
}

//==============================================================================
// The window in the ad's states. The drawing: a line painted with the brush, and hand.png.

/** The line's height on the canvas (0..1 up) at `x` (0..1 across): the same curve as wave() in
    hero/tools/hand_film.py, where the finger draws it. */
float heroWave (float x)
{
    const auto u = juce::jlimit (0.0f, 1.2f, (x - 0.25f) / 0.25f);
    return 0.655f + 0.06f * std::sin (u * 4.0f * juce::MathConstants<float>::pi) * std::pow (juce::jlimit (0.0f, 1.0f, u / 0.6f), 1.2f);
}

void paintHeroLine (ArtDocument& drawing, float from, float to)
{
    constexpr int parts = 240;
    const auto at = [] (float x) { return juce::Point<float> (x * ArtDocument::paintWidth, (1.0f - heroWave (x)) * ArtDocument::paintHeight); };
    BrushStroke stroke;
    stroke.radiusY = 6.0f;
    stroke.radiusX = 7.25f;
    stroke.softness = 0.6f;

    for (int i = 0; i < parts; ++i)
    {
        stroke.from = at (from + (to - from) * i / parts);
        stroke.to = at (from + (to - from) * (i + 1) / parts);
        drawing.paintStroke (stroke);
    }
}

void saveArea (Take& take, juce::Rectangle<int> area, const juce::File& file, float scale)
{
    file.getParentDirectory().createDirectory();
    savePng (take.editor->createComponentSnapshot (area, true, scale), file);
}

void configureHeroUi (ArtFreqProcessor& p)
{
    setParameter (p, params::id::length, 3.0f);     // 2 bars
    setParameter (p, params::id::density, 256.0f);
    setView (p, -14.0f);                             // the picture's own range of levels, not all of it white
}

void filmHeroStates (const juce::File& outputDir)
{
    const auto dir = outputDir.getChildFile ("e-states");
    const auto handFile = outputDir.getChildFile ("e-pic/hand.png");
    const juce::Rectangle<int> canvasArea { 4, 108, 824, 496 }, inspectorArea { 841, 96, 279, 512 };

    const auto drawing = [&] (float lineEnd, bool handShown)
    {
        auto d = pictureDrawing (handFile, 0.0f, 1.0f, 20.0f, 20000.0f, "hand.png");
        d.objects.back().visible = handShown;
        paintHeroLine (d, -0.02f, lineEnd);
        return d;
    };

    {   // the painted line at every step of the Density knob; then the Layers list, hand.png off and on
        Take take ("e-line", false, configureHeroUi, outputDir, drawing (0.25f, false));
        take.writeMain = false;
        take.bpm = heroBpm;
        take.advance (2);   // the host's tempo arrives with its first block
        take.editor->selectObject (juce::Uuid::null());
        take.settle();
        saveWindow (take, "window");
        auto* knob = findPart<juce::Slider> (*take.editor, "density");

        for (int i = 0; i < 49; ++i)
        {
            knob->setValue (std::round (16.0 * std::pow (64.0, i / 48.0)), juce::sendNotificationSync);
            take.settle();
            saveArea (take, canvasArea, dir.getChildFile ("line-" + juce::String (i).paddedLeft ('0', 2) + ".png"), 6.0f);
        }

        knob->setValue (256.0, juce::sendNotificationSync);
        take.settle();
        saveArea (take, inspectorArea, dir.getChildFile ("layers-off.png"), 12.0f);
        ui::actions::setObjectVisible (*take.processor, take.processor->getDocument().objects.back().id, true);
        take.settle();
        saveArea (take, inspectorArea, dir.getChildFile ("layers-on.png"), 12.0f);
        take.advance (1);
    }

    for (const auto done : { false, true })   // the canvas with every layer hidden, and the finished drawing
    {
        auto shown = drawing (0.50f, done);
        shown.paintVisible = done;
        Take take (done ? "e-final" : "e-grid", false, configureHeroUi, outputDir, shown);
        take.writeMain = false;
        take.bpm = heroBpm;
        take.advance (2);   // the host's tempo arrives with its first block
        take.editor->selectObject (juce::Uuid::null());
        take.settle();
        saveWindow (take, "window");
        take.pressPlay();                       // and one pass of it, as it sounds
        take.advance (juce::roundToInt (std::ceil (9.0 * 60.0 / heroBpm * framesPerSecond)));
    }

    {   // the brush paints the line's last stretch
        Take take ("e-brush", false, configureHeroUi, outputDir, drawing (0.12f, false));
        take.writeMain = false;
        take.bpm = heroBpm;
        take.advance (2);   // the host's tempo arrives with its first block
        take.content->keyPressed (juce::KeyPress ('b', juce::ModifierKeys(), 'b'));
        pump (30);

        if (auto* toolbar = findPart<ui::shell::Toolbar> (*take.editor, "toolbar"))
        {
            toolbar->brushSize.getSlider().setValue (11.0, juce::sendNotificationSync);
            toolbar->brushSoftness.getSlider().setValue (60.0, juce::sendNotificationSync);
            toolbar->brushStrength.getSlider().setValue (100.0, juce::sendNotificationSync);
        }

        take.settle();
        saveWindow (take, "window");
        const auto area = take.canvas->getDrawingArea();
        const auto at = [&] (float x) { return juce::Point<float> (area.getX() + x * area.getWidth(), area.getY() + (1.0f - heroWave (x)) * area.getHeight()); };
        const auto held = juce::ModifierKeys (juce::ModifierKeys::leftButtonModifier);
        const auto start = at (0.115f);
        take.canvas->mouseDown (mouseEventAt (*take.canvas, start, start, held));
        constexpr int count = 36;

        for (int i = 0; i < count; ++i)
        {
            take.canvas->mouseDrag (mouseEventAt (*take.canvas, at (0.115f + 0.135f * (i + 1) / count), start, held, true));
            take.advance (1);
            pump (30);
            saveArea (take, { 40, 200, 300, 200 }, dir.getChildFile ("brush-" + juce::String (i).paddedLeft ('0', 2) + ".png"), 10.0f);
        }

        take.canvas->mouseUp (mouseEventAt (*take.canvas, at (0.25f), start, {}, true));
        take.advance (1);
    }
}

void filmHeroEmblem (const juce::File& outputDir)
{
    juce::Image image (juce::Image::ARGB, 1200, 1140, true);
    { juce::Graphics g (image); artfreq::ui::drawEmblem (g, image.getBounds().toFloat().reduced (20.0f)); }
    savePng (image, outputDir.getChildFile ("e-emblem.png"));
}
