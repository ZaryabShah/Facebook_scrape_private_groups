#!/usr/bin/env python3
"""
Working Facebook Profile Batch Scraper
Based on the successful test.py approach that actually works!

Uses proper TLS impersonation and browser headers like the working test.py script.
"""
import csv
import json
import re
import time
import random
from pathlib import Path
from typing import Dict, List, Optional
from bs4 import BeautifulSoup
from curl_cffi import requests


class WorkingFacebookScraper:
    def __init__(self):
        self.session = requests.Session()
        self.cookies_file = Path("cookies.json")
        self.scraped_file = Path("facebook_profiles_scraped.csv")
        self.source_file = Path("resolved_with_cookies.csv")
        self.debug_dir = Path("debug_html")
        self.debug_dir.mkdir(exist_ok=True)
        
    def load_cookies(self) -> Dict[str, str]:
        """Load cookies from JSON file"""
        if not self.cookies_file.exists():
            print(f"❌ Cookies file not found: {self.cookies_file}")
            return {}
        
        try:
            with open(self.cookies_file, 'r') as f:
                cookies_data = json.load(f)
            
            # Convert to simple dict format
            cookies = {}
            for cookie in cookies_data:
                if 'name' in cookie and 'value' in cookie:
                    cookies[cookie['name']] = cookie['value']
            
            print(f"✅ Loaded {len(cookies)} cookies from {self.cookies_file}")
            return cookies
        except Exception as e:
            print(f"❌ Error loading cookies: {e}")
            return {}
    
    def build_headers(self) -> Dict[str, str]:
        return {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br, zstd",
            "Cache-Control": "max-age=0",
            "Upgrade-Insecure-Requests": "1",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36",
            "Sec-CH-UA": "\"Not;A=Brand\";v=\"99\", \"Google Chrome\";v=\"139\", \"Chromium\";v=\"139\"",
            "Sec-CH-UA-Full-Version-List": "\"Not;A=Brand\";v=\"99.0.0.0\", \"Google Chrome\";v=\"139.0.7258.128\", \"Chromium\";v=\"139.0.7258.128\"",
            "Sec-CH-UA-Platform": "\"Windows\"",
            "Sec-CH-UA-Platform-Version": "\"15.0.0\"",
            "Sec-CH-UA-Model": "\"\"",
            "Sec-CH-UA-Mobile": "?0",
            "Sec-CH-Prefers-Color-Scheme": "dark",
            "Viewport-Width": "1268",
            "DPR": "1.0",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-User": "?1",
            "Priority": "u=0, i",
            "Referer": "https://www.facebook.com/",
        }
    
    def fetch_profile_data(self, profile_url: str, username: str, cookies: Dict[str, str], retry: bool = True) -> Optional[str]:
        headers = self.build_headers()
        
        # Add random delay like test.py
        time.sleep(random.uniform(0.25, 0.9))
        
        try:
            # First try the about_overview page
            about_url = f"{profile_url}/about_overview"
            
            response = self.session.get(
                about_url,
                headers=headers,
                cookies=cookies,
                impersonate="chrome124",  # KEY: This was missing in our previous attempts!
                timeout=45.0,
                allow_redirects=True,
            )
            
            print(f"   📡 Main attempt: {response.status_code} - {len(response.content)} bytes")
            
            # Check if we got a login wall or poor content
            html_content = response.content
            if self.looks_like_login_wall(html_content) or not self.likely_about_text_present(html_content):
                print("   🔄 Main page failed, trying mobile fallback...")
                
                # Try mobile fallback like test.py
                m_url = about_url.replace("://www.facebook.com/", "://m.facebook.com/").replace("about_overview", "about")
                
                m_response = self.session.get(
                    m_url,
                    headers=headers,
                    cookies=cookies,
                    impersonate="chrome124",
                    timeout=45.0,
                    allow_redirects=True,
                )
                
                print(f"   📱 Mobile attempt: {m_response.status_code} - {len(m_response.content)} bytes")
                
                # Use mobile response if it's better
                if not self.looks_like_login_wall(m_response.content):
                    html_content = m_response.content
                    response = m_response
            
            # Save debug HTML
            debug_file = self.debug_dir / f"{username}.html"
            debug_file.write_bytes(html_content)
            print(f"   💾 Saved debug HTML: {debug_file}")
            
            return html_content.decode('utf-8', errors='ignore')
            
        except Exception as e:
            print(f"   ❌ Error fetching {profile_url}: {e}")
            if retry:
                print("   🔄 Retrying once...")
                time.sleep(2)
                return self.fetch_profile_data(profile_url, username, cookies, retry=False)
            return None
    
    def looks_like_login_wall(self, html: bytes) -> bool:
        lower = html.lower()
        bad_markers = (
            b"you must log in to continue",
            b"/login.php",
            b"checkpoint/",
            b"c_user&quot;:null",
            b"comet/",
            b"this browser is not supported",
        )
        return any(marker in lower for marker in bad_markers)
    
    def likely_about_text_present(self, html: bytes) -> bool:
        needles = (
            b"Work",
            b"Education", 
            b"Places lived",
            b"Relationship",
            b"Overview",
            b"About",
            b"Intro",
        )
        low = html.lower()
        return sum(1 for n in needles if n.lower() in low) >= 2
    
    def extract_profile_info(self, html_content: str, profile_url: str) -> Dict[str, str]:
        try:
            from advanced_facebook_parser import AdvancedFacebookParser
            
            # Use the advanced parser to extract comprehensive profile data
            parser = AdvancedFacebookParser()
            profile_data = parser.parse_html_content(html_content)
            
            # Add the profile URL which the parser doesn't handle
            profile_data['Profile_URL'] = profile_url
            
            print(f"   📛 Extracted name: '{profile_data['Name']}'")
            
            return profile_data
            
        except Exception as e:
            print(f"   ❌ Error parsing HTML: {e}")
            return {
                'Name': '',
                'Profile_URL': profile_url,
                'Company': '',
                'School': '',
                'University': '',
                'Lives_in': '',
                'From': '',
                'Engaged_to': 'No relationship info to show',
                'Raw_About_Text': 'No workplaces to show | No schools to show | No places to show | No relationship info to show'
            }
    
    def load_existing_urls(self) -> set:
        existing_urls = set()
        
        if self.scraped_file.exists():
            try:
                with open(self.scraped_file, 'r', encoding='utf-8', newline='') as f:
                    reader = csv.reader(f)
                    next(reader, None)  # Skip header
                    
                    for row in reader:
                        if len(row) >= 2 and row[1].strip():
                            # Normalize URL
                            url = row[1].strip().rstrip('/')
                            if '/www.facebook.com/' in url:
                                username = url.split('/www.facebook.com/')[-1].split('/')[0].split('?')[0]
                                existing_urls.add(username)
                            
                print(f"📊 Found {len(existing_urls)} already processed profiles")
            except Exception as e:
                print(f"⚠️  Error reading existing data: {e}")
        
        return existing_urls
    
    def load_all_profiles(self) -> List[str]:
        """Load all profile URLs from source file"""
        profiles = []
        
        try:
            with open(self.source_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and 'facebook.com/' in line:
                        # Extract username from URL
                        if '/www.facebook.com/' in line:
                            username = line.split('/www.facebook.com/')[-1].split('/')[0].split('?')[0]
                            if username and username not in ['', 'www', 'facebook']:
                                profiles.append(username)
            
            print(f"📊 Loaded {len(profiles)} total profiles from {self.source_file}")
        except Exception as e:
            print(f"❌ Error loading profiles: {e}")
            
        return profiles
    
    def save_profile_immediately(self, profile_data: Dict[str, str]):
        try:
            # Check if file exists and has header
            file_exists = self.scraped_file.exists()
            
            with open(self.scraped_file, 'a', encoding='utf-8', newline='') as f:
                writer = csv.writer(f)
                
                # Write header if file is new
                if not file_exists:
                    writer.writerow(['Name', 'Profile_URL', 'Company', 'School', 'University', 'Lives_in', 'From', 'Engaged_to', 'Raw_About_Text'])
                
                # Write profile data
                writer.writerow([
                    profile_data['Name'],
                    profile_data['Profile_URL'],
                    profile_data['Company'],
                    profile_data['School'],
                    profile_data['University'],
                    profile_data['Lives_in'],
                    profile_data['From'],
                    profile_data['Engaged_to'],
                    profile_data['Raw_About_Text']
                ])
            
            print(f"   ✅ Saved: {profile_data['Name']} -> {self.scraped_file}")
            
        except Exception as e:
            print(f"   ❌ Error saving profile: {e}")
    
    def run_batch_scraper(self):
        """Run the complete batch scraper"""
        print("🔥 WORKING FACEBOOK PROFILE SCRAPER")
        print("=" * 60)
        
        # Load cookies
        cookies = self.load_cookies()
        if not cookies:
            print("❌ No cookies loaded. Cannot proceed.")
            return
        
        # Load existing and new profiles
        existing_urls = self.load_existing_urls()
        all_profiles = self.load_all_profiles()
        
        # Filter unprocessed profiles
        unprocessed = [p for p in all_profiles if p not in existing_urls]
        
        print(f"\n📈 PROCESSING ANALYSIS:")
        print(f"   • Total profiles in source: {len(all_profiles):,}")
        print(f"   • Already processed: {len(existing_urls):,}")
        print(f"   • Remaining to process: {len(unprocessed):,}")
        print(f"   • Completion: {len(existing_urls) / len(all_profiles) * 100:.1f}%")
        
        if not unprocessed:
            print("\n🎉 All profiles already processed!")
            return
        
        print(f"\n⚠️  About to process {len(unprocessed):,} profiles")
        print("   This may take several hours to complete.")
        
        # Confirm before starting
        response = input("\n🤔 Do you want to continue? (y/n): ").strip().lower()
        if response != 'y':
            print("❌ Aborted by user")
            return
        
        print("\n🚀 STARTING WORKING SCRAPER")
        print(f"   Processing {len(unprocessed):,} remaining profiles...")
        print(f"   Using proper TLS impersonation and browser headers")
        print("-" * 60)
        
        success_count = 0
        
        for i, username in enumerate(unprocessed, 1):
            profile_url = f"https://www.facebook.com/{username}"
            
            print(f"\n[{i:,}/{len(unprocessed):,}] Processing: {username}")
            print(f"   🔗 URL: {profile_url}")
            
            # Fetch profile data
            html_content = self.fetch_profile_data(profile_url, username, cookies)
            
            if html_content:
                # Extract profile information
                profile_data = self.extract_profile_info(html_content, profile_url)
                
                # Save immediately
                self.save_profile_immediately(profile_data)
                success_count += 1
                
                print(f"   ✅ Success! ({success_count}/{i})")
            else:
                print(f"   ❌ Failed to fetch data")
            
            # Progress update every 50 profiles
            if i % 50 == 0:
                print(f"\n📊 PROGRESS UPDATE:")
                print(f"   • Processed: {i:,}/{len(unprocessed):,} ({i/len(unprocessed)*100:.1f}%)")
                print(f"   • Successful: {success_count:,} ({success_count/i*100:.1f}%)")
                print(f"   • Estimated time remaining: {((len(unprocessed) - i) * 2) / 60:.1f} minutes")
        
        print(f"\n🎉 BATCH PROCESSING COMPLETE!")
        print(f"   • Total processed: {len(unprocessed):,}")
        print(f"   • Successful: {success_count:,}")
        print(f"   • Success rate: {success_count/len(unprocessed)*100:.1f}%")
        print(f"   • Data saved to: {self.scraped_file}")


def main():
    scraper = WorkingFacebookScraper()
    scraper.run_batch_scraper()


if __name__ == "__main__":
    main()
