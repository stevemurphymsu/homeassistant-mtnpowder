"""Test sample feed data."""


def _assert_keys(value, expected):
    """Assert a feed object contains exactly the expected attributes."""
    assert set(value) == set(expected)


def test_sample_feed_loading(sample_feed):
    """Test that sample feed can be loaded and has expected structure."""
    assert sample_feed is not None
    assert "Resorts" in sample_feed
    assert isinstance(sample_feed["Resorts"], list)
    assert len(sample_feed["Resorts"]) > 0

    resort = sample_feed["Resorts"][0]
    _assert_keys(
        sample_feed,
        {"LastUpdate", "Resorts"},
    )
    _assert_keys(
        resort,
        {
            "CurrentConditions",
            "DigitalSignage",
            "Forecast",
            "GettingHere",
            "LastUpdate",
            "LayoutOptions",
            "MountainAreas",
            "Name",
            "OperatingStatus",
            "ParkingAreasDescription",
            "ParkingAreasMapUrl",
            "ParkingAreasReservationLink",
            "ParkingLotAlerts",
            "ParkingLots",
            "Roads",
            "SnowReport",
            "stats",
        },
    )
    _assert_keys(
        resort["SnowReport"],
        {
            "AdditionalText",
            "Alert",
            "AnnualAverageSnowfallCm",
            "AnnualAverageSnowfallIn",
            "ApiMetrics",
            "BaseArea",
            "BaseConditions",
            "GroomedTrails",
            "GroomingActive",
            "LastUpdate",
            "LastUpdatedLift",
            "LiftNotification",
            "MidMountainArea",
            "News",
            "OpenHalfpipes",
            "OpenNightParks",
            "OpenNightTrails",
            "OpenTerrainAcres",
            "OpenTerrainHectares",
            "Report",
            "SafetyReport",
            "SafetyReportFrench",
            "SeasonTotalCm",
            "SeasonTotalIn",
            "SecondarySeasonTotalCm",
            "SecondarySeasonTotalIn",
            "SnowBaseRangeCM",
            "SnowBaseRangeIn",
            "SnowMakingActive",
            "Station4",
            "Station5",
            "Station6",
            "StormRadar",
            "StormRadarButtonText",
            "StormTotalCM",
            "StormTotalIn",
            "SummitArea",
            "TotalActivities",
            "TotalHalfpipes",
            "TotalLifts",
            "TotalNightParks",
            "TotalNightTrails",
            "TotalOpenActivities",
            "TotalOpenLifts",
            "TotalOpenParks",
            "TotalOpenTrails",
            "TotalParkFeatures",
            "TotalParks",
            "TotalTerrainAcres",
            "TotalTerrainHectares",
            "TotalTrails",
            "TotalTrailsMakingSnow",
        },
    )

    condition_fields = {
        "Conditions",
        "Default",
        "DewPointC",
        "DewPointF",
        "FeedSavedTime",
        "Humidity",
        "Icon",
        "IconFA",
        "Name",
        "PressureIN",
        "PressureMB",
        "Skies",
        "TemperatureC",
        "TemperatureF",
        "TemperatureHighC",
        "TemperatureHighF",
        "TemperatureLowC",
        "TemperatureLowF",
        "UvIndex",
        "WindChillC",
        "WindChillF",
        "WindDirection",
        "WindGustsKph",
        "WindGustsMph",
        "WindStrengthKph",
        "WindStrengthMph",
    }
    assert set(resort["CurrentConditions"]) == {
        "Base",
        "MidMountain",
        "Station4",
        "Station5",
        "Station6",
        "Station7",
        "Summit",
    }
    for conditions in resort["CurrentConditions"].values():
        _assert_keys(conditions, condition_fields)
    _assert_keys(resort["CurrentConditions"]["Base"]["IconFA"], {"Name", "Style"})

    forecast = resort["Forecast"]
    _assert_keys(
        forecast,
        {
            "DayComments",
            "FeedSavedTime",
            "FiveDay",
            "ForecastedSnowCm",
            "ForecastedSnowIn",
            "FourDay",
            "NightComments",
            "OneDay",
            "TempHighC",
            "TempHighF",
            "TempHigh_c",
            "TempLowC",
            "TempLowF",
            "ThreeDay",
            "TwoDay",
        },
    )
    forecast_day_fields = {
        "avewind",
        "conditions",
        "date",
        "forecasted_snow_cm",
        "forecasted_snow_day_cm",
        "forecasted_snow_day_in",
        "forecasted_snow_in",
        "forecasted_snow_night_cm",
        "forecasted_snow_night_in",
        "icon",
        "icon_fa",
        "skies",
        "temp_high_c",
        "temp_high_f",
        "temp_low_c",
        "temp_low_f",
    }
    for day in ("OneDay", "TwoDay", "ThreeDay", "FourDay", "FiveDay"):
        _assert_keys(forecast[day], forecast_day_fields)
    _assert_keys(forecast["OneDay"]["avewind"], {"dir", "kph", "mph"})
    _assert_keys(forecast["OneDay"]["icon_fa"], {"name", "style"})

    area = resort["MountainAreas"][0]
    _assert_keys(
        area,
        {
            "Activities",
            "Id",
            "LastUpdate",
            "Lifts",
            "Name",
            "OpenTrailsCount",
            "TotalTrailsCount",
            "Trails",
        },
    )
    _assert_keys(
        area["Trails"][0],
        {
            "Difficulty",
            "Glades",
            "Grooming",
            "Id",
            "Moguls",
            "MountainAreaName",
            "Name",
            "NightSkiing",
            "Nordic",
            "RunOfTheDay",
            "SnowMaking",
            "Status",
            "StatusEnglish",
            "StatusId",
            "TerrainParkFeatures",
            "TerrainParkOnRun",
            "Touring",
            "TrailIcon",
            "TrailSummary",
            "UpdateDate",
        },
    )
    _assert_keys(
        area["Lifts"][0],
        {
            "FirstTracks",
            "Hours",
            "Id",
            "LiftIcon",
            "LiftType",
            "MountainAreaName",
            "Name",
            "NightHours",
            "Status",
            "StatusEnglish",
            "StatusId",
            "UpdateDate",
            "WaitTime",
            "WaitTimeStatus",
            "WaitTimeString",
        },
    )
    _assert_keys(
        area["Activities"][0],
        {"Hours", "Id", "LinkUrl", "Name", "Status", "StatusEnglish", "UpdateDate"},
    )
    weekdays = {
        "Friday",
        "Monday",
        "Saturday",
        "Sunday",
        "Thursday",
        "Tuesday",
        "Wednesday",
    }
    for hours in (
        area["Lifts"][0]["Hours"],
        area["Activities"][0]["Hours"],
        resort["ParkingLots"][0]["Hours"],
    ):
        _assert_keys(hours, weekdays)
        for day in hours.values():
            _assert_keys(day, {"Open", "Close"})

    _assert_keys(
        resort["LayoutOptions"],
        {
            "AdditionalResources",
            "Disclaimer",
            "Maps",
            "PrimaryWeather",
            "SecondaryWeather",
            "SnowfallChart",
            "Weather",
            "soldOut",
        },
    )
    _assert_keys(
        resort["LayoutOptions"]["Maps"][0],
        {"MapType", "MapUrl", "ThumbnailUrl", "Title"},
    )
    _assert_keys(resort["LayoutOptions"]["AdditionalResources"][0], {"Title", "Url"})
    _assert_keys(
        resort["Roads"][0],
        {"ChainsRequired", "Name", "Status", "StatusEnglish", "Summary"},
    )
    _assert_keys(
        resort["ParkingLots"][0],
        {"Hours", "Lat", "Lng", "Name", "NumberOfSpots", "SanityID"},
    )
    _assert_keys(resort["ParkingLotAlerts"][0], {"GeneralLots"})

    snow_report = resort["SnowReport"]
    _assert_keys(
        snow_report["LastUpdatedLift"],
        {
            "Aerial Tram",
            "American Express",
            "Ballhooter",
            "Basin Express",
            "Carpenter Express",
            "Chair 1",
            "Chair 5",
            "Discovery",
            "Explorer Express",
            "Gondola",
            "Great Escape Quad",
            "Heaven's Gate Quad",
            "High 5 Express",
            "Link",
            "Lowell Thomas Express",
            "MC 16",
            "Mt. Rainier Scenic Gondola",
            "Olympia Express",
            "Open-Air Gondola",
            "Panorama Upper",
            "Pika Place Carpet ",
            "Powderhorn II",
            "Public Carpet",
            "Steamboat Gondola",
            "Sterling Express",
            "Summit Express",
            "T\u00e9l\u00e9cabine Casino Express",
            "Weider Express",
            "Western Express",
        },
    )
    for key in (
        "BaseArea",
        "MidMountainArea",
        "SummitArea",
        "Station4",
        "Station5",
        "Station6",
    ):
        _assert_keys(
            snow_report[key],
            {
                "BaseCm",
                "BaseIn",
                "Last24HoursCm",
                "Last24HoursIn",
                "Last48HoursCm",
                "Last48HoursIn",
                "Last72HoursCm",
                "Last72HoursIn",
                "Last7DaysCm",
                "Last7DaysIn",
                "Name",
                "SinceLiftsClosedCm",
                "SinceLiftsClosedIn",
            },
        )
    _assert_keys(
        snow_report["ApiMetrics"][0],
        {
            "Imperial",
            "Label",
            "LabelFrench",
            "LastUpdate",
            "Location",
            "Metric",
            "Name",
            "Type",
        },
    )
