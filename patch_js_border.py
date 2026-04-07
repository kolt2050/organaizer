import re

app_js_path = r'v:\git\organaizer\frontend\js\app.js'
with open(app_js_path, 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Update render
render_old = """                     background-color: ${area.color};
                     border-radius: ${area.border_radius}px;
                 ">"""
render_new = """                     background-color: ${area.color};
                     border-radius: ${area.border_radius}px;
                     border: ${area.border_width || 0}px ${area.border_style || 'solid'} ${area.border_color || '#000000'};
                 ">"""
text = text.replace(render_old, render_new)

# 2. Update showEditAreaPanel
edit_old = """    document.getElementById('editAreaBorderRadius').value = areaData.border_radius;
    document.getElementById('editAreaWidth').value = areaData.width;
    document.getElementById('editAreaHeight').value = areaData.height;"""
    
edit_new = """    document.getElementById('editAreaBorderRadius').value = areaData.border_radius;
    document.getElementById('editAreaBorderWidth').value = areaData.border_width || 0;
    document.getElementById('editAreaBorderColor').value = areaData.border_color || '#000000';
    document.getElementById('editAreaBorderStyle').value = areaData.border_style || 'solid';
    
    document.getElementById('editAreaWidth').value = areaData.width;
    document.getElementById('editAreaHeight').value = areaData.height;"""
text = text.replace(edit_old, edit_new)

# 3. Update form submit
submit_old = """        const br = parseInt(document.getElementById('editAreaBorderRadius').value);
        const w = parseInt(document.getElementById('editAreaWidth').value);
        const h = parseInt(document.getElementById('editAreaHeight').value);
        
        updateArea(aId, {
            color: col,
            border_radius: br,
            width: w,
            height: h
        });"""

submit_new = """        const br = parseInt(document.getElementById('editAreaBorderRadius').value);
        const bw = parseInt(document.getElementById('editAreaBorderWidth').value);
        const bc = document.getElementById('editAreaBorderColor').value;
        const bs = document.getElementById('editAreaBorderStyle').value;
        const w = parseInt(document.getElementById('editAreaWidth').value);
        const h = parseInt(document.getElementById('editAreaHeight').value);
        
        updateArea(aId, {
            color: col,
            border_radius: br,
            border_width: bw,
            border_color: bc,
            border_style: bs,
            width: w,
            height: h
        });"""
text = text.replace(submit_old, submit_new)

# 4. Update createArea default
create_old = """                color: 'transparent',
                border_radius: 0
            });
        }"""
        
create_new = """                color: 'transparent',
                border_radius: 0,
                border_width: 2,
                border_color: '#007bff',
                border_style: 'solid'
            });
        }"""
text = text.replace(create_old, create_new)

# Let's fix the drawing mode CSS just in case if someone draws, it's solid by default, since they wanted `solid` type.
# But it's defined in style.css so I won't change drawing-area there automatically unless needed. This is enough for the actual created area to exist.

with open(app_js_path, 'w', encoding='utf-8') as f:
    f.write(text)

print("Patch applied for borders.")
