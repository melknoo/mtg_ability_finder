package com.abilityfinder.app

import android.os.Bundle
import android.text.Editable
import android.text.TextWatcher
import android.view.View
import android.widget.Toast
import androidx.activity.enableEdgeToEdge
import androidx.appcompat.app.AppCompatActivity
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.recyclerview.widget.LinearLayoutManager
import com.abilityfinder.app.databinding.ActivityMainBinding
import java.util.Locale

class MainActivity : AppCompatActivity() {

    private lateinit var binding: ActivityMainBinding
    private lateinit var adapter: AbilityAdapter
    private lateinit var all: List<Ability>
    private var german: Boolean = true

    override fun onCreate(savedInstanceState: Bundle?) {
        enableEdgeToEdge()
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)
        applyWindowInsets()

        all = AbilityRepository.load(this)
        german = Locale.getDefault().language != "en"

        adapter = AbilityAdapter(all, german)
        binding.recyclerView.layoutManager = LinearLayoutManager(this)
        binding.recyclerView.adapter = adapter

        binding.langToggle.check(if (german) R.id.btnDe else R.id.btnEn)
        binding.langToggle.addOnButtonCheckedListener { _, checkedId, isChecked ->
            if (!isChecked) return@addOnButtonCheckedListener
            german = checkedId == R.id.btnDe
            applyFilter(binding.searchInput.text?.toString().orEmpty())
        }

        binding.searchInput.addTextChangedListener(object : TextWatcher {
            override fun beforeTextChanged(s: CharSequence?, st: Int, c: Int, a: Int) {}
            override fun onTextChanged(s: CharSequence?, st: Int, b: Int, c: Int) {}
            override fun afterTextChanged(s: Editable?) {
                applyFilter(s?.toString().orEmpty())
            }
        })

        applyFilter("")

        // Check for updated ability data in the background (offline-safe).
        AbilityRepository.refreshFromRemote(this) { fresh ->
            if (fresh != null) {
                all = fresh
                applyFilter(binding.searchInput.text?.toString().orEmpty())
                Toast.makeText(this, R.string.data_updated, Toast.LENGTH_SHORT).show()
            }
        }
    }

    /**
     * Android 15+ (and always from targetSdk 36) draws the app edge-to-edge.
     * Pad the root by the system bars, display cutout and keyboard so the
     * search field and list are never hidden behind them.
     */
    private fun applyWindowInsets() {
        val root = binding.root
        val baseLeft = root.paddingLeft
        val baseTop = root.paddingTop
        val baseRight = root.paddingRight
        val baseBottom = root.paddingBottom
        ViewCompat.setOnApplyWindowInsetsListener(root) { view, windowInsets ->
            val insets = windowInsets.getInsets(
                WindowInsetsCompat.Type.systemBars() or
                    WindowInsetsCompat.Type.displayCutout() or
                    WindowInsetsCompat.Type.ime()
            )
            view.setPadding(
                baseLeft + insets.left,
                baseTop + insets.top,
                baseRight + insets.right,
                baseBottom + insets.bottom
            )
            WindowInsetsCompat.CONSUMED
        }
    }

    private fun applyFilter(query: String) {
        val results = AbilityRepository.search(all, query)
        adapter.update(results, german)
        binding.emptyState.visibility = if (results.isEmpty()) View.VISIBLE else View.GONE
    }
}
