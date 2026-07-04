"""Tests for job scraper."""
import pytest
from unittest.mock import patch, MagicMock
from job_scraper import (
    scrape_greenhouse_jobs,
    scrape_lever_jobs,
    scrape_ashby_jobs,
    scrape_smartrecruiters_jobs,
    scrape_jobvite_jobs,
    calculate_fit_score,
    save_job_to_db,
    scrape_company,
    get_high_fit_jobs,
)

@patch("job_scraper.requests.get")
def test_scrape_greenhouse_jobs(mock_get):
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "jobs": [
            {
                "title": "Software Engineer",
                "location": {"name": "Remote"},
                "id": 123,
                "content": "Job description",
            }
        ]
    }
    mock_get.return_value = mock_resp

    jobs = scrape_greenhouse_jobs("google")
    assert len(jobs) == 1
    assert jobs[0]["title"] == "Software Engineer"
    assert jobs[0]["location"] == "Remote"
    assert "google/jobs/123" in jobs[0]["url"]

@patch("job_scraper.requests.get")
def test_scrape_lever_jobs(mock_get):
    mock_resp = MagicMock()
    mock_resp.json.return_value = [
        {
            "text": "Frontend Developer",
            "id": "abc",
            "categories": {"location": "San Francisco"},
            "description": "Job description",
        }
    ]
    mock_get.return_value = mock_resp

    jobs = scrape_lever_jobs("airbnb")
    assert len(jobs) == 1
    assert jobs[0]["title"] == "Frontend Developer"
    assert jobs[0]["location"] == "San Francisco"

@patch("job_scraper.requests.post")
def test_scrape_ashby_jobs(mock_post):
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "data": {
            "jobBoard": {
                "teams": [
                    {
                        "name": "Engineering",
                        "jobs": [
                            {
                                "id": "ashby-1",
                                "title": "Backend Engineer",
                                "locationName": "Remote",
                                "employmentType": "Full-time",
                            }
                        ],
                    }
                ]
            }
        }
    }
    mock_post.return_value = mock_resp

    jobs = scrape_ashby_jobs("stripe")
    assert len(jobs) == 1
    assert jobs[0]["title"] == "Backend Engineer"
    assert jobs[0]["location"] == "Remote"

@patch("job_scraper.requests.get")
def test_scrape_smartrecruiters_jobs(mock_get):
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "content": [
            {
                "name": "Mobile Engineer",
                "ref": "http://ref-url",
                "location": {"city": "Berlin"},
                "description": {"text": "Description text"},
            }
        ]
    }
    mock_get.return_value = mock_resp

    jobs = scrape_smartrecruiters_jobs("spotify")
    assert len(jobs) == 1
    assert jobs[0]["title"] == "Mobile Engineer"
    assert jobs[0]["location"] == "Berlin"

@patch("job_scraper.requests.get")
def test_scrape_jobvite_jobs(mock_get):
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "jobs": [
            {
                "title": "Data Scientist",
                "url": "http://jobvite-url",
                "location": "Boston",
                "description": "Description text",
            }
        ]
    }
    mock_get.return_value = mock_resp

    jobs = scrape_jobvite_jobs("twitter")
    assert len(jobs) == 1
    assert jobs[0]["title"] == "Data Scientist"
    assert jobs[0]["location"] == "Boston"

@patch("job_scraper.ask_resume_agent")
def test_calculate_fit_score(mock_ask_agent):
    mock_ask_agent.return_value = "0.85"
    job = {"title": "Software Engineer", "company": "TestCo", "location": "Remote", "description": "Needs Python"}
    profile = {"name": "John", "target_roles": ["Engineer"], "skills": ["Python"], "location": "Remote", "experience": []}
    
    score = calculate_fit_score(job, profile)
    assert score == 0.85
    mock_ask_agent.assert_called_once()

@patch("job_scraper.get_connection")
def test_save_job_to_db(mock_get_conn):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_get_conn.return_value = mock_conn
    mock_conn.cursor.return_value = mock_cursor
    
    # Simulate first time insert
    mock_cursor.rowcount = 1
    mock_cursor.lastrowid = 42
    
    job = {"title": "Engineer", "company": "TestCo", "url": "http://test", "description": "Desc", "source": "greenhouse"}
    job_id = save_job_to_db(job, 0.9)
    
    assert job_id == 42
    mock_conn.commit.assert_called_once()

@patch("job_scraper.scrape_greenhouse_jobs")
@patch("job_scraper.load_profile")
@patch("job_scraper.calculate_fit_score")
@patch("job_scraper.save_job_to_db")
def test_scrape_company_orchestration(mock_save, mock_fit, mock_profile, mock_scrape_greenhouse):
    mock_profile.return_value = {}
    mock_scrape_greenhouse.return_value = [{"title": "Engineer", "company": "Google", "url": "http://url"}]
    mock_fit.return_value = 0.95
    mock_save.return_value = 1
    
    # Use patch to mock time.sleep so the test runs instantly
    with patch("time.sleep"):
        jobs = scrape_company("Google", platforms=["greenhouse"])
    
    assert len(jobs) == 1
    assert jobs[0]["fit_score"] == 0.95
    mock_scrape_greenhouse.assert_called_once_with("Google")
    mock_fit.assert_called_once()
    mock_save.assert_called_once()

@patch("job_scraper.get_connection")
def test_get_high_fit_jobs(mock_get_conn):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_get_conn.return_value = mock_conn
    mock_conn.cursor.return_value = mock_cursor
    
    mock_cursor.fetchall.return_value = [
        (1, "Title", "Company", "Url", "Desc", 0.9, "2026-07-04"),
    ]
    
    jobs = get_high_fit_jobs(0.7)
    assert len(jobs) == 1
    assert jobs[0]["id"] == 1
    assert jobs[0]["fit_score"] == 0.9
