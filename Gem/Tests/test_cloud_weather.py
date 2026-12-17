"""Contract checks for cloud weather integration shader and CPU state.

Run with Python 3 (stdlib only). These guard the CPU/shader contract for
accumulated wind, history reset separation, finite-depth reprojection, and the
configurable weather/view fades; runtime captures cover the GPU result.
"""
import re
import unittest
from pathlib import Path


GEM = Path(__file__).resolve().parents[1]
CLOUD_SHADER = (GEM / "Assets/Shaders/Cloudscape/CloudscapeCS.azsl").read_text()
REPROJECTION_SHADER = (GEM / "Assets/Shaders/Cloudscape/CloudscapeReprojectionCS.azsl").read_text()
CONSTANT_DATA_CPP = (GEM / "Code/Source/Renderer/CloudscapeShaderConstantData.cpp").read_text()


def strip_comments(source):
    source = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
    return re.sub(r"//[^\n]*", "", source)


def function_body(source, signature):
    code = strip_comments(source)
    start = code.index("{", code.index(signature)) + 1
    depth = 1
    for index in range(start, len(code)):
        if code[index] == "{":
            depth += 1
        elif code[index] == "}":
            depth -= 1
            if depth == 0:
                return code[start:index]
    raise ValueError(f"unbalanced braces after {signature}")


class WeatherReadinessTests(unittest.TestCase):
    def test_wind_advection_uses_accumulated_offset(self):
        body = function_body(CLOUD_SHADER, "float3 ApplyWindEffect(")
        self.assertIn("m_windOffsetKm", body)
        self.assertNotIn("SceneSrg::m_time", body)
        self.assertNotIn("m_windSpeedKmPerSec", body)

    def test_weather_map_edge_fade_is_optional_and_smooth(self):
        body = function_body(CLOUD_SHADER, "float4 GetWeatherData(")
        self.assertIn("if (PassSrg::m_weatherMapEdgeFade > 0.0)", body)
        self.assertIn("min(edgeDistance.x, edgeDistance.y)", body)
        smoothstep = re.search(r"data \*= (fade \* fade \* \(3\.0 - 2\.0 \* fade\));", body)[1]
        values = [eval(smoothstep, {"__builtins__": {}}, {"fade": fade}) for fade in (0.0, 0.25, 0.5, 0.75, 1.0)]
        self.assertEqual(values[0], 0.0)
        self.assertEqual(values[-1], 1.0)
        self.assertEqual(values, sorted(values))

    def test_view_distance_fade_uses_configured_range(self):
        body = function_body(CLOUD_SHADER, "float4 GetCloudColor(")
        self.assertIn("PassSrg::m_cloudViewDistanceFadeStartKm", body)
        self.assertIn("PassSrg::m_cloudViewDistanceFadeEndKm", body)
        self.assertIn("alphaReduceEndDistance - alphaReduceStartDistance", body)
        self.assertNotIn("10 * 1024.0", body)

    def test_continuous_weather_does_not_reset_history(self):
        body = function_body(
            CONSTANT_DATA_CPP,
            "bool CloudscapeShaderConstantData::RequiresHistoryReset(const CloudscapeShaderConstantData& rhs) const",
        )
        for continuous in (
            "m_globalCloudCoverage",
            "m_globalCloudDensity",
            "m_windSpeedKmPerSec",
            "m_windDirection",
            "m_cloudTopOffsetKm",
            "m_windOffsetKm",
            "m_weatherMapEdgeFade",
            "m_cloudViewDistanceFadeStartKm",
            "m_cloudViewDistanceFadeEndKm",
            "m_sunColor",
            "m_sunLightIntensity",
            "m_ambientLightColor",
            "m_ambientLightIntensity",
            "m_cloudMaterialProperties",
        ):
            self.assertNotIn(continuous, body)
        for structural in (
            "m_uvwScale",
            "m_maxMipLevels",
            "m_minRayMarchingSteps",
            "m_maxRayMarchingSteps",
            "m_planetRadiusKm",
            "m_cloudSlabDistanceAboveSeaLevelKm",
            "m_cloudSlabThicknessKm",
            "m_weatherMapSizeKm",
        ):
            self.assertIn(structural, body)

    def test_simulation_clock_anchor_rederives_wind_offset(self):
        controller = (GEM / "Code/Source/Clients/Components/CloudscapeComponentController.cpp").read_text()
        body = function_body(controller, "void CloudscapeComponentController::SetCloudSimulationTimeSeconds(")
        self.assertIn("m_cloudSimulationTimeSeconds = simulationTimeSeconds", body)
        self.assertIn("m_windOffsetKm =", body)
        self.assertIn("GetCloudWindAdvectionKmPerSec", body)
        self.assertIn("SubmitShaderConstantData()", body)
        self.assertIn("simulationTimeSeconds >= 0.0", body)

    def test_reprojection_accounts_for_cloud_motion_at_slab_depth(self):
        body = function_body(REPROJECTION_SHADER, "bool GetPreviousPixel(")
        self.assertIn("m_cloudSlabThicknessKm * 0.5", body)
        self.assertIn("worldPosKm + PassSrg::m_cloudDisplacementDeltaKm", body)
        self.assertIn("m_viewProjectionPrevMatrix", body)
        self.assertIn("RaySphereClosestHitWS", body)


if __name__ == "__main__":
    unittest.main(verbosity=2)
