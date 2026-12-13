# Run & Explore — Visual identity and artistic direction

Give the application a distinctive visual identity based on a **whimsical Japanese kawaii aesthetic**.

This is a private travel application for two people exploring Japan together. It should feel like a charming, playful little travel companion rather than a conventional route planner, navigation tool or fitness application. The intended aesthetic is deliberately cute, slightly childlike, cosy and occasionally silly, with a sense of adventure and discovery.

## Artistic direction

Draw inspiration from:

- Japanese kawaii culture.
- Sanrio and Sumikko Gurashi character design.
- Studio Ghibli's warmth, sense of wonder, natural environments and nostalgic atmosphere.
- Japanese illustrated stationery, sticker books and travel journals.
- Hand-illustrated adventure maps and nature journals.

Combine these influences into an original and cohesive visual identity rather than directly reproducing existing characters.

Prioritise the cute and playful kawaii aesthetic, with subtle Ghibli-inspired atmospheric elements that evoke curiosity, nature, exploration and the enjoyment of small everyday adventures.

## Visual design

- Use a harmonious palette of warm creams, sakura pink, matcha green, soft lavender and other complementary pastel colours.
- Use rounded shapes, soft borders, charming typography and small illustrated details.
- Incorporate little stars, flowers, paw prints, clouds, leaves and other playful decorative elements where appropriate.
- Make discoveries along a route feel like little treasures waiting to be found.
- Present routes and journeys with a sense of adventure rather than purely functional navigation.
- Use charming, original illustrations and icons for destinations, shrines, parks, bathing facilities and other points of interest.
- Consider presenting route summaries and selected stops in a style reminiscent of illustrated travel journals.
- Give loading, empty and error states their own personality.
- Avoid generic dashboard aesthetics, conventional fitness tracker styling and overly corporate-looking UI components.
- Give the application a handcrafted personality.

The design should feel cohesive throughout the application rather than like a conventional interface with decorative illustrations added afterwards.

## Map and route presentation

Extend the visual identity naturally into the map interface without compromising geographical clarity or navigation usability.

- Use distinctive, cute map markers with easily recognisable silhouettes and category-specific illustrations.
- Give the starting point, destination and intermediate stops their own visual personalities.
- Use harmonious but clearly distinguishable colours and line styles for different routes and running and walking segments. Do not rely on colour alone.
- Consider subtle decorative details around route summaries, distance indicators and estimated travel times.
- Make selected discoveries feel like little collected treasures or stickers in a travel journal.
- Keep map overlays, controls and popups visually consistent with the rest of the application.

The underlying map must remain clear, legible and practical. Decorative elements must not obscure streets, geographical features, routes, attribution or navigation information.

## Animated mascot

The “Your journey” bar always uses the original Miso cat. Cover illustrations have their own characters and artwork.

Introduce an original, exceptionally cute and slightly silly animal mascot, preferably a small, round cat that acts as a little travelling and running companion.

The mascot should occasionally appear to have a life of its own within the application, with a recognisable personality and a consistent visual appearance.

Possible behaviours include:

- Occasionally walking or jogging across the bottom of the screen.
- Peeking out from behind interface elements.
- Studying a little map or compass while a route is being calculated.
- Searching with a magnifying glass while discovering interesting places.
- Wearing a tiny running backpack, headband or other travelling accessories.
- Becoming comically exhausted after calculating a particularly long route.
- Sleeping, stretching or yawning when idle.
- Celebrating when a route has been successfully planned.
- Looking confused when no suitable discoveries or bathing facilities are found.
- Relaxing in a little bath with a towel on its head when bathing facilities are displayed.
- Reacting playfully when clicked or tapped.
- Occasionally wearing accessories or costumes appropriate to the surroundings, season or activity.
- Occasionally appearing with a second little animal travelling companion.

Animations should be charming, occasionally unexpected and humorous, rather than repetitive or distracting. A few well-executed animations with genuine personality are preferable to many mediocre ones. Subtle variations and occasional unexpected behaviours can help make the mascot feel alive without requiring constant animation. The examples are creative suggestions, not a requirement to implement every animation.

The mascot should complement the application rather than dominate it.

## Technical requirements

Code quality and maintainability are important. Do not sacrifice clean architecture for decorative effects.

- Keep decorative components and animations separate from application and business logic.
- Encapsulate mascot rendering, animation and behaviour in a dedicated, reusable component.
- Prefer lightweight SVG assets and CSS keyframe animations.
- Use minimal vanilla JavaScript where needed to coordinate mascot behaviour and occasional interactions.
- Keep illustration assets and animation styles organised in dedicated locations.
- Centralise design tokens using the chosen styling system or CSS custom properties.
- Reuse colours, typography, spacing, borders and decorative components consistently.
- Avoid unnecessary dependencies, excessive JavaScript, duplicated styling and overengineering.
- Avoid introducing animation frameworks unless there is a compelling technical reason.
- Ensure animations do not cause layout shifts, interfere with interaction, obscure map controls or significantly impact performance.
- Respect `prefers-reduced-motion` and accessibility requirements. Provide a way to suppress persistent animation if needed.
- Ensure decorative assets remain sharp across different screen sizes and pixel densities.
- Keep all functional components fully usable without animations.

Where appropriate, create reusable original SVG illustrations rather than relying exclusively on emoji or generic icon libraries.

The implementation should remain compact, elegant and straightforward to maintain.

## User experience

The application will primarily be used on mobile devices while travelling around Japan, potentially outdoors, while running or while navigating unfamiliar neighbourhoods.

Prioritise:

- Usability and responsiveness.
- Readability, including in bright outdoor conditions.
- Comfortable touch targets.
- Clear geographical information.
- Fast loading and modest resource consumption.
- Unobstructed access to essential controls.
- A consistent and intuitive visual hierarchy.

Use decorative details generously enough to establish a distinctive personality, but selectively enough that the application never feels cluttered.

Pastel colours must not come at the expense of sufficient contrast and readability. Provide visible focus states and accessible labels for icon-only controls. Communicate loading, errors and success with meaningful text as well as mascot reactions.

The cuteness should enhance the experience without obstructing its practical purpose.

The desired emotional response is **delight, curiosity, warmth and amusement**. Planning a route should feel like the beginning of a little adventure together, and discovering an unexpected place should feel like finding a hidden treasure.

The application should feel like a small, lovingly crafted world of its own.

## Implementation approach

Before implementing the visual layer, establish:

- A coherent artistic direction.
- A consistent colour palette and typography system.
- A small collection of reusable interface components.
- An original mascot design with a consistent visual identity.
- A lightweight illustration and animation system.

Implement the design incrementally alongside the application's functional development.

Establish the visual identity early so that subsequent features naturally follow the same design language, but do not allow decorative work to delay the implementation of essential routing and discovery functionality.

Make reasonable artistic decisions independently. Prioritise originality, cohesion and charm over the quantity of decorative elements.

The final application should feel like a thoughtfully illustrated, interactive Japanese adventure journal with practical route-planning capabilities.
