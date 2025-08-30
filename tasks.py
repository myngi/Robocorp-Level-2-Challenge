from robocorp.tasks import task
from robocorp import browser
from RPA.HTTP import HTTP
from RPA.Tables import Tables
from RPA.PDF import PDF
from RPA.Archive import Archive
import os
import shutil

# Defining variables
ORDERS_CSV_URL = "https://robotsparebinindustries.com/orders.csv"
ORDERS_CSV_FILE = "orders.csv"
ROBOT_URL = "https://robotsparebinindustries.com/#/robot-order"

@task
def order_robots_from_RobotSpareBin():
    """
    Orders robots from RobotSpareBin Industries Inc.
    Saves the order HTML receipt as a PDF file.
    Saves the screenshot of the ordered robot.
    Embeds the screenshot of the robot to the PDF receipt.
    Creates ZIP archive of the receipts and the images.
    """
    browser.configure(
        slowmo=100,
    )
    # cleaning up previous stuff
    empty_output_folders()
    
    # opening the website
    open_robot_order_website()
    page = browser.page()
    # handling the popup
    close_annoying_modal(page) 
    
    # downloading and storing the .csv
    download_orders_csvfile()
    orders_table = get_orders()

    # Processing each order.
    for row in orders_table:
        order_number = row["Order number"]
        # logging the order
        print(f"Processing order number: {order_number}")
        # filling the order
        fill_the_form(page, row)
        preview_the_robot(page)
        #click submit
        submit_the_order(page)
        #storing receip and screenshot, then combining them
        receipt_pdf_path = store_receipt_as_pdf(page, order_number)
        robot_screenshot_path = screenshot_robot(page, order_number)
        embed_screenshot_to_receipt(robot_screenshot_path, receipt_pdf_path)

        go_to_order_another_robot(page)
        # handling the popup
        close_annoying_modal(page)
    # archiving the receipts
    archive_receipts()
    
def empty_output_folders():
    """
    Performs a cleanup operation by deleting and then re-creating
    the designated output directories to ensure a clean run.
    """
    if os.path.exists("output/receipts"):
        shutil.rmtree("output/receipts")
    if os.path.exists("output/robot_screenshots"):
        shutil.rmtree("output/robot_screenshots")
    
    os.makedirs("output/receipts", exist_ok=True)
    os.makedirs("output/robot_screenshots", exist_ok=True)

def open_robot_order_website():
    """Navigates the browser to the robot order website using a predefined URL."""
    browser.goto(ROBOT_URL)

def download_orders_csvfile():
    """
    Retrieves the orders CSV file from a specified URL and saves it
    to the local file system.
    """
    http = HTTP()
    http.download(url=ORDERS_CSV_URL, target_file=ORDERS_CSV_FILE, overwrite=True)

def get_orders():
    """
    Reads the downloaded CSV file and converts its contents into a
    structured data table for subsequent processing.
    """
    tables = Tables()
    orders_table = tables.read_table_from_csv(ORDERS_CSV_FILE)
    return orders_table

def close_annoying_modal(page):
    """
    Locates and clicks the button on the modal that appears upon
    initial website load, thereby dismissing it.
    """
    page.click("div.modal-content button.btn-dark")

def fill_the_form(page, order_row):
    """
    Populates the robot order form using data retrieved from a single
    row of the orders data table.
    """
    page.select_option("#head", str(order_row["Head"]))
    page.click(f"input[name='body'][value='{order_row['Body']}']")
    page.fill("input[placeholder='Enter the part number for the legs']", str(order_row["Legs"]))
    page.fill("#address", order_row["Address"])

def preview_the_robot(page):
    """
    Clicks the 'Preview' button to render a visual representation of the
    configured robot on the webpage.
    """
    page.click("button:text('Preview')")

def submit_the_order(page):
    """
    Initiates the order submission process and includes a robust retry
    mechanism to handle potential server errors.
    """
    while True:
        page.click("#order")
        page.wait_for_selector("#order-another, .alert-danger", timeout=10000)
        
        if page.is_visible("#order-another"):
            print("Order submitted successfully!")
            break
        elif page.is_visible(".alert-danger"):
            print("Order failed, retrying...")
            continue
        else:
            raise Exception("Order failed with an unexpected error.")

def go_to_order_another_robot(page):
    """
    Clicks the 'Order another robot' button to navigate to a new, empty
    order form for the next iteration.
    """
    page.click("#order-another")

def store_receipt_as_pdf(page, order_number):
    """
    Saves the on-screen order receipt as a PDF file for archival purposes.
    The file name incorporates the order number for unique identification.
    """
    pdf = PDF()
    
    # Same path is used for the temporary png and the final PDF
    temp_image_path = f"output/receipts/receipt_{order_number}.png"
    pdf_path = f"output/receipts/receipt_{order_number}.pdf"
    
    os.makedirs(os.path.dirname(pdf_path), exist_ok=True)
    
    # Take receiptscreenshot and save as png.
    page.locator("#receipt").screenshot(path=temp_image_path)
    
    # Convert the temporary PNG into a PDF file directly.
    pdf.add_files_to_pdf(
        files=[temp_image_path],
        target_document=pdf_path
    )
    
    # Remove the temporary image file as it is no longer needed.
    os.remove(temp_image_path)
    
    return pdf_path

def screenshot_robot(page, order_number):
    """
    Captures and stores a screenshot of the visual robot preview.
    The file name includes the order number for proper association.
    """
    screenshot_path = f"output/robot_screenshots/robot_{order_number}.png"
    os.makedirs(os.path.dirname(screenshot_path), exist_ok=True)
    page.locator("#robot-preview-image").screenshot(path=screenshot_path)
    return screenshot_path

def embed_screenshot_to_receipt(screenshot_path, pdf_path):
    """
    Integrates the robot screenshot into the order receipt PDF.
    The final document is saved as a new file, and temporary files are removed.
    """
    pdf = PDF()
    combined_pdf_path = pdf_path.replace(".pdf", "_combined.pdf")
    pdf.add_files_to_pdf(
        files=[pdf_path, screenshot_path],
        target_document=combined_pdf_path
    )
    os.remove(pdf_path)
    os.remove(screenshot_path)

def archive_receipts():
    """
    Compresses all generated receipt PDFs into a single ZIP archive,
    facilitating streamlined output artifact management.
    """
    archive = Archive()
    archive.archive_folder_with_zip("output/receipts", "output/receipts.zip")
