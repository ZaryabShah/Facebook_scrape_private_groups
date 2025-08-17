import json
import csv
import time
import os
import re
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

class FlexibleGroupScraper:
    """Flexible Facebook group member scraper that adapts to any group structure"""
    
    def __init__(self, cookies_file="cookies.json"):
        self.cookies_file = cookies_file
        self.driver = None
        self.members_data = []
        self.xpath_pattern = None
        self.base_xpath = None
        self.variable_part = None
        
    def setup_driver(self):
        """Setup Chrome driver with options"""
        chrome_options = Options()
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
        
        self.driver = webdriver.Chrome(options=chrome_options)
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
    def load_cookies(self):
        """Load cookies from the cookies.json file"""
        try:
            if os.path.exists(self.cookies_file):
                with open(self.cookies_file, 'r') as f:
                    cookies = json.load(f)
                    
                # First navigate to Facebook to set the domain
                self.driver.get("https://www.facebook.com")
                time.sleep(2)
                
                # Add each cookie
                for cookie in cookies:
                    try:
                        cookie_dict = {
                            'name': cookie.get('name'),
                            'value': cookie.get('value'),
                            'domain': cookie.get('domain', '.facebook.com'),
                        }
                        if 'path' in cookie:
                            cookie_dict['path'] = cookie['path']
                        if 'secure' in cookie:
                            cookie_dict['secure'] = cookie['secure']
                        if 'httpOnly' in cookie:
                            cookie_dict['httpOnly'] = cookie['httpOnly']
                            
                        self.driver.add_cookie(cookie_dict)
                    except Exception as e:
                        print(f"Failed to add cookie {cookie.get('name', 'unknown')}: {e}")
                        continue
                        
                print("✅ Cookies loaded successfully!")
                return True
        except Exception as e:
            print(f"❌ Error loading cookies: {e}")
            return False
    
    def get_user_input(self):
        """Get group URL, XPaths, and number of profiles from user"""
        print("\n🔍 Flexible Facebook Group Member Scraper")
        print("=" * 50)
        
        # Get group URL
        group_url = "https://www.facebook.com/groups/223447318037512/members"
        
        # Hardcoded XPaths
        xpaths = [
            "/html/body/div[1]/div/div[1]/div/div[3]/div/div/div[1]/div[1]/div/div[2]/div/div/div[4]/div/div/div/div/div/div/div/div/div/div/div[2]/div[13]/div/div[2]/div/div[1]",
            "/html/body/div[1]/div/div[1]/div/div[3]/div/div/div[1]/div[1]/div/div[2]/div/div/div[4]/div/div/div/div/div/div/div/div/div/div/div[2]/div[13]/div/div[2]/div/div[2]",
            "/html/body/div[1]/div/div[1]/div/div[3]/div/div/div[1]/div[1]/div/div[2]/div/div/div[4]/div/div/div/div/div/div/div/div/div/div/div[2]/div[13]/div/div[2]/div/div[3]"
        ]
        
        print("✅ Using hardcoded XPaths")
        
        # Analyze XPath pattern
        if not self.analyze_xpath_pattern(xpaths):
            print("❌ Could not detect XPath pattern. Please check your XPaths.")
            return None, None, None
        
        # Get number of profiles to scrape
        print(f"\n📊 How many member profiles do you want to scrape?")
        print("   - Enter a number (e.g., 100)")
        print("   - Enter 'test' to scrape first 10 profiles")
        
        while True:
            try:
                user_input = input("\n👉 Number of profiles: ").strip().lower()
                
                if user_input == 'test':
                    num_profiles = 10
                    break
                elif user_input.isdigit():
                    num_profiles = int(user_input)
                    if num_profiles <= 0:
                        print("❌ Please enter a positive number!")
                        continue
                    elif num_profiles > 10000:
                        print("⚠️ That's a lot of profiles! Are you sure? (y/n)")
                        confirm = input().strip().lower()
                        if confirm != 'y':
                            continue
                    break
                else:
                    print("❌ Please enter a number or 'test'")
                    continue
                    
            except KeyboardInterrupt:
                print("\n👋 Cancelled by user")
                return None, None, None
            except Exception as e:
                print(f"❌ Error: {e}")
                continue
        
        return group_url, num_profiles, xpaths
    
    def analyze_xpath_pattern(self, xpaths):
        """Analyze XPaths to find the pattern"""
        try:
            print(f"\n🔍 Analyzing XPath pattern...")
            
            # Find common parts and differences
            xpath_parts = []
            for xpath in xpaths:
                parts = xpath.split('/')
                xpath_parts.append(parts)
            
            # Find the differing part (usually a div number)
            common_prefix = []
            for i in range(min(len(parts) for parts in xpath_parts)):
                parts_at_position = [parts[i] for parts in xpath_parts]
                if len(set(parts_at_position)) == 1:
                    common_prefix.append(parts_at_position[0])
                else:
                    # Found the differing part
                    differing_index = i
                    break
            
            # Extract the pattern
            base_parts = xpath_parts[0][:differing_index]
            suffix_parts = xpath_parts[0][differing_index + 1:]
            
            # Find the numeric pattern
            differing_parts = [parts[differing_index] for parts in xpath_parts]
            numbers = []
            
            for part in differing_parts:
                # Extract number from div[X] format
                match = re.search(r'div\[(\d+)\]', part)
                if match:
                    numbers.append(int(match.group(1)))
                else:
                    # Try to find any number in the part
                    nums = re.findall(r'\d+', part)
                    if nums:
                        numbers.append(int(nums[-1]))  # Take the last number
            
            if len(numbers) >= 3:
                # Check if it's a sequence
                if all(numbers[i] + 1 == numbers[i + 1] for i in range(len(numbers) - 1)):
                    start_num = numbers[0]
                    
                    # Create the pattern
                    self.base_xpath = '/' + '/'.join(base_parts)
                    self.variable_part = differing_parts[0]  # Template for the variable part
                    self.suffix_xpath = '/' + '/'.join(suffix_parts) if suffix_parts else ''
                    self.start_number = start_num
                    
                    print(f"✅ Pattern detected!")
                    print(f"   📍 Base: {self.base_xpath}")
                    print(f"   🔄 Variable: {self.variable_part} (starting from {start_num})")
                    print(f"   📍 Suffix: {self.suffix_xpath}")
                    
                    return True
            
            print("❌ Could not detect a sequential pattern in the XPaths")
            return False
            
        except Exception as e:
            print(f"❌ Error analyzing XPath pattern: {e}")
            return False
    
    def generate_xpaths(self, count):
        """Generate XPaths based on the detected pattern"""
        xpaths = []
        
        for i in range(count):
            current_num = self.start_number + i
            
            # Replace the number in the variable part
            if 'div[' in self.variable_part:
                current_variable = re.sub(r'div\[(\d+)\]', f'div[{current_num}]', self.variable_part)
            else:
                current_variable = re.sub(r'\d+', str(current_num), self.variable_part)
            
            # Construct the full XPath
            full_xpath = f"{self.base_xpath}/{current_variable}{self.suffix_xpath}"
            xpaths.append(full_xpath)
        
        return xpaths
    
    def extract_member_info(self, xpath):
        """Extract member name and profile link from a given xpath"""
        try:
            element = self.driver.find_element(By.XPATH, xpath)
            
            # Try to find profile link (a tag with href containing facebook.com)
            link_elements = element.find_elements(By.TAG_NAME, "a")
            
            for link in link_elements:
                href = link.get_attribute("href")
                if href and "facebook.com" in href:
                    # Check if it's a profile URL (not group, page, etc.)
                    if any(pattern in href for pattern in ["/profile.php", "/people/", "/user/"]):
                        name = link.text.strip()
                        if name:  # Only add if we found a name
                            # Convert group member URLs to clean profile URLs
                            if "/groups/" in href and "/user/" in href:
                                # Extract user ID and create clean profile URL
                                match = re.search(r'/user/(\d+)', href)
                                if match:
                                    user_id = match.group(1)
                                    clean_url = f"https://www.facebook.com/profile.php?id={user_id}"
                                    return {
                                        "name": name,
                                        "profile_url": clean_url
                                    }
                            else:
                                return {
                                    "name": name,
                                    "profile_url": href
                                }
            
            # If no profile link found, try to get any text content
            text_content = element.text.strip()
            if text_content:
                return {
                    "name": text_content,
                    "profile_url": "Not found"
                }
                
        except NoSuchElementException:
            pass  # Element not found for this xpath
        except Exception as e:
            print(f"⚠️ Error extracting from xpath {xpath}: {e}")
        
        return None
    
    def scrape_group_members(self, group_url, num_profiles):
        """Main scraping function"""
        print(f"\n🚀 Starting to scrape {num_profiles} members...")
        
        # Setup driver
        self.setup_driver()
        
        try:
            # Load cookies
            if not self.load_cookies():
                print("⚠️ Warning: Could not load cookies. You may need to login manually.")
            
            # Navigate to group members page
            print(f"📍 Navigating to: {group_url}")
            self.driver.get(group_url)
            time.sleep(10)
            
            # Do initial scrolling to load content
            print("📜 Loading initial content...")
            for i in range(5):
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(2)
            
            # Generate XPaths based on pattern
            xpaths = self.generate_xpaths(num_profiles)
            print(f"📋 Generated {len(xpaths)} XPaths based on your pattern")
            
            # Extract member information
            successful_extractions = 0
            
            for i, xpath in enumerate(xpaths, 1):
                print(f"🔍 Processing member {i}/{len(xpaths)}...", end=" ")
                
                # Scroll down every 10 members to load more content
                if i % 10 == 0:
                    print(f"\n📜 Scrolling to load more content... ({i}/{num_profiles})")
                    for scroll_count in range(3):
                        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                        time.sleep(1)
                    time.sleep(5)
                    print("✅ Content loaded, continuing...")
                    print(f"🔍 Processing member {i}/{len(xpaths)}...", end=" ")
                
                member_info = self.extract_member_info(xpath)
                if member_info:
                    self.members_data.append(member_info)
                    successful_extractions += 1
                    print(f"✅ {member_info['name']}")
                else:
                    print("❌ Not found")
                
                # Add small delay
                time.sleep(0.3)
            
            print(f"\n🎉 Scraping completed!")
            print(f"📊 Successfully extracted: {successful_extractions}/{num_profiles} members")
            return successful_extractions > 0
            
        except Exception as e:
            print(f"❌ Error during scraping: {e}")
            return False
        finally:
            if self.driver:
                self.driver.quit()
    
    def save_to_csv(self, filename=None):
        """Save scraped data to CSV file"""
        if not self.members_data:
            print("❌ No data to save!")
            return False
        
        if not filename:
            timestamp = int(time.time())
            filename = f"facebook_group_members_{timestamp}.csv"
        
        try:
            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = ['name', 'profile_url']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                writer.writeheader()
                for member in self.members_data:
                    writer.writerow(member)
            
            print(f"\n💾 Data saved to: {filename}")
            print(f"📊 Total members saved: {len(self.members_data)}")
            
            # Show sample of extracted data
            print(f"\n📋 Sample of extracted data:")
            for i, member in enumerate(self.members_data[:3], 1):
                print(f"   {i}. {member['name']} -> {member['profile_url']}")
            
            if len(self.members_data) > 3:
                print(f"   ... and {len(self.members_data) - 3} more")
            
            return True
            
        except Exception as e:
            print(f"❌ Error saving to CSV: {e}")
            return False

def main():
    """Main function to run the flexible group scraper"""
    scraper = FlexibleGroupScraper()
    
    # Get user input
    group_url, num_profiles, xpaths = scraper.get_user_input()
    
    if not all([group_url, num_profiles, xpaths]):
        print("❌ Missing required information. Exiting.")
        return
    
    # Start scraping
    success = scraper.scrape_group_members(group_url, num_profiles)
    
    if success:
        # Save to CSV
        scraper.save_to_csv()
        print("\n✅ Scraping completed successfully!")
    else:
        print("\n❌ Scraping failed!")

if __name__ == "__main__":
    main()
