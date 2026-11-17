from direct.showbase.ShowBase import ShowBase
from direct.gui.DirectGui import DirectButton
from panda3d.core import TextNode

class MyApp(ShowBase):
    def __init__(self):
        super().__init__()
        
        # 1. Load an object so there is actual visual data to capture
        self.model = loader.loadModel("models/panda")
        self.model.reparentTo(render)
        self.model.setPos(0, 15, -2)
        
        # 2. Build the visual "Start" button on screen
        # text: label on the button
        # scale: changes the size of the button
        # pos: placement coordinates (X, Y, Z) on screen
        # command: the function that executes when clicked
        self.start_btn = DirectButton(
            text="Start Capture", 
            scale=0.1, 
            pos=(0, 0, -0.7), 
            command=self.capture_window_pixels
        )

    def capture_window_pixels(self):
        print("\n--- Button Clicked: Capturing Screen ---")
        
        # 1. Instantly pull a screenshot texture container from VRAM
        tex = base.win.getScreenshot()
        if not tex:
            print("Error: Could not grab screenshot.")
            return

        # 2. Extract dimensions
        width = tex.getXSize()
        height = tex.getYSize()
        
        # 3. Pull the raw binary RAM image stream
        ram_buffer = tex.getRamImage()
        # Convert raw binary buffer to a standard, readable Python integer list
        raw_pixels = memoryview(ram_buffer).tolist()
        
        # 4. Convert the flat list into a readable 2D grid: grid[row][column]
        # Note: getScreenshot() stores bytes in standard BGRA format
        pixel_grid = []
        bytes_per_pixel = 4
        row_size = width * bytes_per_pixel
        
        for row_idx in range(height):
            row_start = row_idx * row_size
            row_end = row_start + row_size
            flat_row = raw_pixels[row_start:row_end]
            
            # Group every 4 bytes together into single [B, G, R, A] lists
            structured_row = [flat_row[i:i+4] for i in range(0, len(flat_row), bytes_per_pixel)]
            pixel_grid.append(structured_row)
            
        # --- SCREENSHOT DATA IS NOW COMPLETELY READABLE ---
        print(f"Success! Generated a 2D grid matching window size: {width}x{height}")
        
        # Example 1: Read the exact pixel in the exact middle of the screen
        mid_x = width // 2
        mid_y = height // 2
        middle_pixel = pixel_grid[mid_y][mid_x] # [Blue, Green, Red, Alpha]
        
        print(f"Center Pixel coordinate ({mid_x}, {mid_y}) color values:")
        print(f"  - Red:   {middle_pixel[2]}")
        print(f"  - Green: {middle_pixel[1]}")
        print(f"  - Blue:  {middle_pixel[0]}")

app = MyApp()
app.run()