// The demo takes: a pointer that uses the plug-in's window, on a song's clock.
//
//   ArtFreqAdReel <out> --takes demo --bpm 124 --demo script.txt [--song song.wav] [--name take]
//
// The script is plain text, one step a line, and every step is something a user does. A pointer
// position goes to the window as a real mouse event (the way the operating system hands it over),
// so the buttons light up, go down and do their own work, the brush paints and the boxes drag.
// The pointer itself is not in the pictures (a window never contains it): where it is in every
// picture is in <name>.json ("pointer"), and the edit draws it there.
//
//   plugin fx | instrument          which plug-in's window
//   start <frame>                   the picture of the ad the take starts at (the song goes on from there)
//   set <parameter id> <value>      a setting it opens with
//   text <word> t0 t1 low high [font]   something already drawn (an opened project), a word
//   picture <file> t0 t1 low high   ... or a picture
//   roll on | off                   write pictures, or only play on
//   until <beat>                    wait there with the pointer still
//   move <where> <beats>            the pointer goes there
//   place <where>                   it is there at once (before the pictures start)
//   down | up | click               the button
//   path <beats> t,hz t,hz ...      through these places on the canvas in one smooth movement
//   trace <beats> t,hz t,hz ...     the same, but evenly across, at the playhead's own pace
//   brush <size> <soft> <strength>  the brush's three sliders (before the pictures start)
//   carry <file> | drop             a file dragged in from outside the window, let go
//   type <letters> <beats a letter>
//   empty                           everything in the text box selected and deleted
//   expect <text>                   the text box says so now, or the take fails
//   key <esc|b|v|delete>
//   mark <name>
//
// <where> is the id of a part of the window (its middle), id:x,y (0 to 1 across and down it),
// id#n (choice n of a switch), @t,hz (a place on the canvas), box, box-tl, box-tr, box-bl, box-br,
// box-t, box-b (the selected box and its handles), +x,y (that much further, in points) or x,y.

struct Hand
{
    explicit Hand (Take& t) : take (t) {}

    juce::ComponentPeer& peer() const { return *take.editor->getPeer(); }

    /** The film's own clock. By the clock on the wall, a double-click filmed at full size is two slow clicks. */
    juce::int64 filmTime() const { return begun + static_cast<juce::int64> (take.frames) * 1000 / static_cast<juce::int64> (framesPerSecond); }
    juce::int64 begun = juce::Time::currentTimeMillis();

    void send (bool pointerToo = true)
    {
        // The (virtual) display's own pointer goes along, because buttons ask where it is. Not with the button held: the
        // display knows of no button, and its own events would let go of what is being dragged.
        if (! held && pointerToo)
            juce::Desktop::setMousePosition (at.roundToInt());

        // An event of the display's own (a window came or went under the pointer) carries the buttons of the last event it
        // knows. Left alone it says "no button" in the middle of a drag, and the drag ends there.
        auto& known = juce::ModifierKeys::currentModifiers;
        known = held ? known.withoutMouseButtons().withFlags (juce::ModifierKeys::leftButtonModifier) : known.withoutMouseButtons();

        if (held && wasHeld)
            dropped = dropped || ! juce::Desktop::getInstance().getMainMouseSource().isDragging();

        wasHeld = held;

        if (file.isNotEmpty())
        {
            juce::ComponentPeer::DragInfo info;
            info.files.add (file);
            info.position = at.roundToInt();
            peer().handleDragMove (info);
        }
        else
            peer().handleMouseEvent (juce::MouseInputSource::InputSourceType::mouse, at, held ? juce::ModifierKeys (juce::ModifierKeys::leftButtonModifier) : juce::ModifierKeys(),
                                     juce::MouseInputSource::defaultPressure, juce::MouseInputSource::defaultOrientation, filmTime());

        changedIf (held || file.isNotEmpty());
    }

    void changedIf (bool did) { if (did) changed = take.frames; }

    juce::String shape() const
    {
        if (file.isNotEmpty())
            return "file";

        auto* under = take.editor->getComponentAt (at.roundToInt());

        if (under == nullptr)
            return "arrow";

        const auto cursor = under->getMouseCursor();
        const std::pair<juce::MouseCursor::StandardCursorType, const char*> names[] {
            { juce::MouseCursor::NoCursor, "none" }, { juce::MouseCursor::PointingHandCursor, "hand" }, { juce::MouseCursor::DraggingHandCursor, "move" },
            { juce::MouseCursor::UpDownLeftRightResizeCursor, "move" }, { juce::MouseCursor::IBeamCursor, "text" }, { juce::MouseCursor::CrosshairCursor, "cross" } };

        for (const auto& [type, word] : names)
            if (cursor == type)
                return word;

        return "arrow";
    }

    /** One picture, and where the pointer was in it. */
    void picture()
    {
        if (! take.writeMain)
            return take.advance (1);

        take.pointer.add (juce::Array<juce::var> { take.frames, at.x, at.y, held ? 1 : 0, shape() });
        take.film();
    }

    enum class Pace { gentle, even, across };

    void goThrough (const std::vector<juce::Point<float>>& points, int pictures, Pace pace)
    {
        // Along a Catmull-Rom curve by its length, so the speed is even; slow at both ends.
        std::vector<juce::Point<float>> fine;

        for (size_t k = 0; k + 1 < points.size(); ++k)
        {
            const auto a = points[k > 0 ? k - 1 : 0], b = points[k], c = points[k + 1], d = points[juce::jmin (k + 2, points.size() - 1)];

            for (int i = 0; i < 64; ++i)
            {
                const auto t = static_cast<float> (i) / 64.0f;
                fine.push_back ((b * 2.0f + (c - a) * t + (a * 2.0f - b * 5.0f + c * 4.0f - d) * (t * t) + (b * 3.0f - a - c * 3.0f + d) * (t * t * t)) * 0.5f);
            }
        }

        fine.push_back (points.back());
        std::vector<float> length { 0.0f };

        for (size_t k = 1; k < fine.size(); ++k)
            length.push_back (length.back() + (pace == Pace::across ? std::abs (fine[k].x - fine[k - 1].x) : fine[k].getDistanceFrom (fine[k - 1])));

        constexpr int steps = 8;   // mouse events a picture, as a real mouse sends them

        for (int i = 1; i <= pictures * steps; ++i)
        {
            const auto t = static_cast<float> (i) / static_cast<float> (pictures * steps);
            const auto s = pace == Pace::across ? t : pace == Pace::gentle ? t * t * t * (10.0f + t * (-15.0f + 6.0f * t)) : t * 0.6f + 0.4f * t * t * (3.0f - 2.0f * t);
            const auto want = s * length.back();
            const auto k = static_cast<size_t> (std::lower_bound (length.begin(), length.end(), want) - length.begin());
            const auto j = juce::jlimit<size_t> (1, fine.size() - 1, k);
            const auto span = length[j] - length[j - 1];
            at = fine[j - 1] + (fine[j] - fine[j - 1]) * (span > 0.0f ? (want - length[j - 1]) / span : 1.0f);
            send (i % steps == 0);

            if (i % steps == 0)
                picture();
        }
    }

    void moveTo (juce::Point<float> to, int pictures)
    {
        const auto way = to - at;
        const juce::Point<float> side (-way.y, way.x);   // a hand turns about the wrist: a slight bow, except with something held
        goThrough ({ at, at + way * 0.5f + side * (held ? 0.0f : 0.06f), to }, juce::jmax (1, pictures), Pace::gentle);
    }

    void press (bool isDown)
    {
        pump (60);
        held = isDown;
        send();
        pump (20);
        changed = take.frames;

        if (! isDown)
        {
            check (! dropped, "the button stayed down from press to release");
            dropped = false;
        }
    }

    Take& take;
    juce::Point<float> at { 900.0f, 760.0f };
    bool held = false, wasHeld = false, dropped = false;
    juce::String file;
    int changed = 0;
};

void filmDemo (const juce::File& outputDir, const juce::File& scriptFile, const juce::String& name)
{
    auto lines = juce::StringArray::fromLines (scriptFile.loadFileAsString());
    check (! lines.isEmpty(), "the demo's script");
    auto effect = false;
    auto start = 0;
    std::vector<std::pair<juce::String, float>> settings;
    ArtDocument drawing;
    const auto cwd = juce::File::getCurrentWorkingDirectory();

    const auto place = [] (ArtObject& object, const juce::StringArray& w, int from)
    {
        object.startTime = w[from].getFloatValue();
        object.endTime = w[from + 1].getFloatValue();
        object.lowHz = w[from + 2].getFloatValue();
        object.highHz = w[from + 3].getFloatValue();
    };

    std::vector<juce::StringArray> steps;

    for (const auto& line : lines)
    {
        auto w = juce::StringArray::fromTokens (line.upToFirstOccurrenceOf ("//", false, false), " \t", "\"");
        w.removeEmptyStrings();

        if (w.isEmpty())
            continue;

        for (auto& one : w)
            one = one.unquoted();

        if (w[0] == "plugin")        effect = w[1] == "fx";
        else if (w[0] == "start")    start = w[1].getIntValue();
        else if (w[0] == "set")      settings.emplace_back (w[1], w[2].getFloatValue());
        else if (w[0] == "text")
        {
            auto object = ArtDocument::makeTextObject (w[1].replaceCharacter ('|', '\n'), 100.0f, 1000.0f);
            place (object, w, 2);
            object.fontIndex = w[6].getIntValue();
            drawing.objects.push_back (object);
        }
        else if (w[0] == "picture")
        {
            const auto image = juce::ImageFileFormat::loadFrom (cwd.getChildFile (w[1]));
            check (image.isValid(), "the picture " + w[1]);
            auto object = ArtDocument::makeImageObject (prepareImportedImage (image), 100.0f, 1000.0f);
            place (object, w, 2);
            drawing.objects.push_back (object);
        }
        else
            steps.push_back (w);
    }

    Take take (name, effect, [&settings] (ArtFreqProcessor& p) { for (const auto& [id, value] : settings) setParameter (p, id.toRawUTF8(), value); }, outputDir, drawing);
    take.writeMain = false;
    take.bpm = heroBpm;

    if (effect)
        take.input = readSong (carvePlan.song);

    take.editor->setTopLeftPosition (0, 0);
    take.editor->addToDesktop (0);
    take.editor->setVisible (true);
    juce::Desktop::setMousePosition ({ 4000, 4000 });
    pump (200);
    take.editor->createComponentSnapshot (take.editor->getLocalBounds(), true, shotScale);
    pump (effect ? 2500 : 300);                       // open for a moment: from then on ArtFreq FX keeps the song it hears
    take.editor->selectObject (juce::Uuid::null());

    // A tip comes up when the pointer rests, by the clock on the wall: while filming that would be after a picture or two.
    if (auto* tips = dynamic_cast<juce::TooltipWindow*> (findComponentWithId (*take.editor, "tooltips")))
        tips->setMillisecondsBeforeTipAppears (10000000);

    const auto latency = take.processor->getLatencySamples();
    const auto lead = (latency + samplesPerFrame - 1) / samplesPerFrame;
    take.songStart = static_cast<int64_t> (start) * samplesPerFrame;
    take.pressPlay (lead * samplesPerFrame - latency);
    take.advance (lead);
    take.marks["ad0"] = lead - start;                 // picture n of the ad is picture ad0 + n of the take

    const auto perBeat = 60.0 / heroBpm * framesPerSecond;
    const auto at = [=] (double beat) { return lead - start + static_cast<int> (std::floor (beat * perBeat + 1.0e-6)); };
    const auto beatsToPictures = [=] (const juce::String& beats) { return juce::jmax (1, juce::roundToInt (beats.getDoubleValue() * perBeat)); };

    Hand hand (take);

    // The canvas measures the real sound a moment after a change, by the clock on the wall, and a picture takes longer to
    // film than to play: here it has done so once that moment has passed in the film.
    constexpr int moment = 10;
    int passes = 0;
    take.beforePicture = [&]
    {
        if (effect)
            if (const auto pass = static_cast<int> ((take.frames - lead + start) / (8.0 * perBeat)); pass != passes)
            {
                passes = pass;
                hand.changed = juce::jmax (hand.changed, take.frames);
            }

        if (take.writeMain && take.frames - hand.changed >= moment && ! take.liveView->isVisible() && ! take.canvas->getPreviewStatus().current)
            take.settle();
    };

    const auto toWindow = [&take] (juce::Component& part, juce::Point<float> p) { return take.editor->getLocalPoint (&part, p); };

    const auto where = [&] (const juce::String& w) -> juce::Point<float>
    {
        const auto pair = [] (const juce::String& s) { return juce::Point<float> (s.upToFirstOccurrenceOf (",", false, false).getFloatValue(), s.fromFirstOccurrenceOf (",", false, false).getFloatValue()); };

        if (w.startsWith ("@"))
        {
            const auto p = pair (w.substring (1));
            const auto area = take.canvas->getDrawingArea();
            return toWindow (*take.canvas, { area.getX() + p.x * area.getWidth(), area.getY() + static_cast<float> (1.0 - take.processor->getScale().toNorm (p.y)) * area.getHeight() });
        }

        if (w.startsWith ("+"))
            return hand.at + pair (w.substring (1));

        if (w.startsWith ("box"))
        {
            const auto id = take.editor->getSelectedObject();
            check (! id.isNull(), "a box is selected");
            const auto* object = take.processor->getDocument().find (id);

            if (object == nullptr)
                return hand.at;

            const auto side = w.fromFirstOccurrenceOf ("-", false, false);
            const auto t = side.contains ("l") ? object->startTime : side.contains ("r") ? object->endTime : 0.5f * (object->startTime + object->endTime);
            const auto& scale = take.processor->getScale();
            const auto low = scale.toNorm (object->lowHz), high = scale.toNorm (object->highHz);
            const auto height = side.startsWith ("t") ? high : side.startsWith ("b") ? low : 0.5 * (low + high);
            const auto area = take.canvas->getDrawingArea();
            return toWindow (*take.canvas, { area.getX() + t * area.getWidth(), area.getY() + static_cast<float> (1.0 - height) * area.getHeight() });
        }

        if (juce::CharacterFunctions::isDigit (w[0]))
            return pair (w);

        const auto id = w.upToFirstOccurrenceOf ("#", false, false).upToFirstOccurrenceOf (":", false, false);
        auto* part = findComponentWithId (*take.editor, id);
        check (part != nullptr && part->isShowing(), "the window shows its '" + id + "'");

        if (part == nullptr)
            return hand.at;

        if (w.contains ("#"))
            if (auto* choice = dynamic_cast<ui::SegmentedControl*> (part))
                return toWindow (*part, choice->getSegmentBounds (w.fromFirstOccurrenceOf ("#", false, false).getIntValue()).getCentre());

        const auto p = w.contains (":") ? pair (w.fromFirstOccurrenceOf (":", false, false)) : juce::Point<float> (0.5f, 0.5f);
        return toWindow (*part, { p.x * static_cast<float> (part->getWidth()), p.y * static_cast<float> (part->getHeight()) });
    };

    for (const auto& w : steps)
    {
        const auto& what = w[0];

        if (what == "until")
        {
            const auto to = at (w[1].getDoubleValue());
            check (take.frames <= to, "on time for beat " + w[1] + " (picture " + juce::String (take.frames) + " of " + juce::String (to) + ")");

            while (take.frames < to)
                hand.picture();
        }
        else if (what == "roll")     { take.writeMain = w[1] == "on"; if (take.writeMain) { take.canvas->repaint(); take.settle(); } }
        else if (what == "move")     hand.moveTo (where (w[1]), beatsToPictures (w[2]));
        else if (what == "place")    { hand.at = where (w[1]); hand.send(); pump (20); }
        else if (what == "down")     { pump (500); hand.press (true); }   // the same: a late event of the way here would drag the stroke across the canvas (much later on a busy machine)
        else if (what == "up")       hand.press (false);
        else if (what == "click")
        {
            pump (120);           // the display's own events of the way here come late; one that lands inside a click makes it a drag
            hand.press (true);

            for (int i = 0; i < 3; ++i)
                hand.picture();

            hand.press (false);
        }
        else if (what == "brush")
        {
            juce::Slider* sliders[3] {};

            if (auto* bar = dynamic_cast<ui::shell::Toolbar*> (findComponentWithId (*take.editor, "toolbar")))
            {
                sliders[0] = &bar->brushSize.getSlider();
                sliders[1] = &bar->brushSoftness.getSlider();
                sliders[2] = &bar->brushStrength.getSlider();
            }
            else if (auto* strip = dynamic_cast<ui::shell::BrushStrip*> (findComponentWithId (*take.editor, "brush-strip")))
            {
                sliders[0] = &strip->brushSize.getSlider();
                sliders[1] = &strip->brushSoftness.getSlider();
                sliders[2] = &strip->brushStrength.getSlider();
            }

            check (sliders[0] != nullptr, "the brush's sliders");

            for (int k = 0; k < 3 && sliders[k] != nullptr; ++k)
                sliders[k]->setValue (w[k + 1].getDoubleValue(), juce::sendNotificationSync);

            pump (30);
        }
        else if (what == "path" || what == "trace")
        {
            std::vector<juce::Point<float>> points { hand.at };

            for (int k = 2; k < w.size(); ++k)
                points.push_back (where ("@" + w[k]));

            hand.goThrough (points, beatsToPictures (w[1]), what == "trace" ? Hand::Pace::across : Hand::Pace::even);
        }
        else if (what == "carry")    { hand.file = cwd.getChildFile (w[1]).getFullPathName(); hand.send(); }
        else if (what == "drop")
        {
            juce::ComponentPeer::DragInfo info;
            info.files.add (hand.file);
            info.position = hand.at.roundToInt();
            hand.peer().handleDragDrop (info);
            pump (60);
            hand.file.clear();
            hand.send();
            hand.changed = take.frames;
        }
        else if (what == "type")
        {
            auto* field = findPart<juce::TextEditor> (*take.editor, "inspector-text");
            auto beat = 0.0;
            const auto from = take.frames;

            for (const auto letter : w[1].replaceCharacter ('|', '\n').replaceCharacter ('_', ' '))
            {
                if (field != nullptr)
                {
                    if (! field->hasKeyboardFocus (true))
                        field->grabKeyboardFocus();

                    if (! field->hasKeyboardFocus (true) && juce::approximatelyEqual (beat, 0.0))
                        field->selectAll();           // no window manager here to give the window the keys: as "Add text" leaves it

                    field->insertTextAtCaret (juce::String::charToString (letter));
                }

                hand.changed = take.frames;
                pump (30);
                beat += w[2].getDoubleValue();

                while (take.frames < from + juce::roundToInt (beat * perBeat))
                    hand.picture();
            }
        }
        else if (what == "key")
        {
            const auto key = w[1] == "esc" ? juce::KeyPress (juce::KeyPress::escapeKey) : w[1] == "delete" ? juce::KeyPress (juce::KeyPress::deleteKey)
                                                                                         : juce::KeyPress (w[1][0], juce::ModifierKeys(), w[1][0]);
            take.content->keyPressed (key);
            hand.changed = take.frames;
            pump (30);
        }
        else if (what == "empty")
        {
            if (auto* field = findPart<juce::TextEditor> (*take.editor, "inspector-text"))
            {
                field->grabKeyboardFocus();
                field->selectAll();
                field->insertTextAtCaret ({});
            }

            hand.changed = take.frames;
            pump (30);
        }
        else if (what == "expect")
        {
            auto* field = findPart<juce::TextEditor> (*take.editor, "inspector-text");
            check (field != nullptr && field->getText() == w[1].replaceCharacter ('|', '\n').replaceCharacter ('_', ' '), "the text now says " + w[1] + (field != nullptr ? " (it says " + field->getText().replaceCharacter ('\n', '|') + ")" : juce::String (" (no text box)")));
        }
        else if (what == "mark")     { take.mark (w[1]); take.noteRects (w[1] + "/"); }
        else
            check (false, "a step called '" + what + "'");
    }

    auto sound = take.output;

    for (auto& channel : sound)
        channel.erase (channel.begin(), channel.begin() + lead * samplesPerFrame);

    check (writeWav (sound, outputDir.getChildFile (name + "-ad.wav")), "write the take on the ad's clock");
}
