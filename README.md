# VolumetricClouds

An O3DE Atom gem that renders a temporal volumetric cloudscape driven by 3D noise
textures, a weather map, and a Directional Light acting as the Sun.

## Components

- **Cloud Texture Compute** — generates the low/high frequency 3D noise textures at runtime.
- **Cloud Texture Asset** — provides a pre-generated 3D texture asset (recommended for shipping/Deck).
- **Cloudscape** — enables the cloud render pass and configures the cloud layer, weather, lighting, and quality.

The cloudscape assumes one active `Cloudscape` component per level; a second one stays inactive.
It inserts passes after the depth prepass and after motion vectors. The cloud raster pass is
placed after `CelestialCycleNightPass` when that pass exists, otherwise immediately before
`GodRaysPass` or `TransparentPass`, so the order is night sky, clouds, god rays, then
transparent objects. The pipeline must contain `DepthPrePass`, `MotionVectorPass`, and `TransparentPass`.

## Quick setup

1. Ensure the gem is enabled in the project and the Asset Processor has processed its shaders/passes.
2. Add a **Sun** entity with a Directional Light component (a CelestialCycle Sun entity works).
3. Create the two 3D noise textures:
   - Add **Cloud Texture Compute** on an entity with a `128` pixel size (low frequency).
   - Add another with a `32` pixel size (high frequency).
   - Add a **Cloud Texture Asset** entity for each pre-generated `.dds` texture instead if you want to avoid the one-time generation cost.
4. Add a **Cloudscape** component and assign:
   - Low Frequency Texture Entity
   - High Frequency Texture Entity
   - Sun Entity
   - Weather Map (RGBA weather texture; RGBA channels are coverage, coverage boost, peak height, and density).
5. Tune the cloud material, coverage/density, cloud slab, and wind settings in the **Shader Constants** group.

The weather map is data, not color: configure its textures to import as **Linear** (not sRGB)
so coverage, height, and density values are not gamma-decoded.

## Rendering notes

- Cloud buffers and temporal history are stored in `R16G16B16A16_FLOAT`.
- The compute shader ray-marches 1 of 16 pixels per frame (4×4 temporal pattern) and
  reprojects history for the remaining pixels at a representative cloud-slab depth, accounting for
  camera motion and wind/top-shift displacement between frames. Camera cuts, texture swaps, and
  structural placement/quality changes reset history; continuous weather, wind, fade, and lighting
  changes converge through reprojection.
- Wind advection uses an accumulated, pause- and time-scale-aware displacement supplied by the CPU
  instead of raw scene time. Public `VolumetricCloudsRequestBus` methods expose the simulation clock
  (`GetCloudSimulationTimeSeconds`, `GetCloudTimeScale`, `SetCloudTimeScale`, `IsCloudPaused`,
  `SetCloudPaused`, `SetCloudSimulationTimeSeconds`) so a weather adapter can mirror the
  authoritative simulation clock. `SetCloudSimulationTimeSeconds` re-derives wind displacement
  from the current wind vector and is intended for first link or clock discontinuities, not
  per-frame updates.
- The weather map is finite by default and can use the `Weather Map Edge Fade` setting to fade
  coverage and density to zero at its borders. Set it to `0` for seamless tiling maps.
- Noise generation uses ordered per-mip compute passes so each mip is filtered from the previous level.
- The cloud compute pass is disabled automatically until all required textures are ready.

## Common settings

| Setting | Notes |
| --- | --- |
| Min / Max Ray Marching Steps | Primary quality vs cost tradeoff. Defaults are 32/64. For Steam Deck-class hardware, try 16/32 first. |
| Cloud Slab Distance / Thickness | Layer altitude above sea level and depth in kilometres. |
| Sun Light Intensity | Peak sunlight multiplier for the cloudscape. |
| Sun Horizon Fade | Degrees around the horizon over which cloud sunlight fades to zero. Default `2°`; `0` disables. |
| Ambient Light Color / Intensity | Sky fill light; modulated by the Sun light, with a small floor that keeps clouds visible at night. |
| Weather Map Size | World size of the weather map in kilometres. |
| Weather Map Edge Fade | Normalized border fraction over which weather coverage and density fade to zero. `0` disables (seamless maps); `0.5` fades across half the map. |
| Cloud Coverage / Density | Coverage threshold and density multiplier. |
| Wind Speed / Direction | Clouds advect with the accumulated simulation clock; Cloud Top Shift adds height-dependent skew. |
| Cloud View Distance Fade Start / End | Camera distance to the cloud-slab inner sphere (km) where opacity starts and finishes fading to zero. Defaults `10.24` / `30.72`. |
| Cloud Material Properties | Absorption/scattering coefficients, Henyey-Greenstein eccentricity, multi-scatter octaves. |

## Performance notes

- Use `Cloud Texture Asset` with pre-generated 3D textures in shipping builds to avoid
  the startup noise-generation dispatch.
- Lower `Min/Max Ray Marching Steps` first; then reduce weather-map resolution or cloud buffer cost if needed.
- `r_cloudsEnabled false` disables the cloud passes without changing scene settings.
- `r_cloudsValidateNoiseMips true` is a diagnostic-only readback of the generated noise mip chain.

## License

MIT. See [LICENSE](LICENSE).
